import asyncio
import json
import logging
from typing import Optional, Callable, Dict
import websockets
from websockets.client import WebSocketClientProtocol
from .storage import storage

logger = logging.getLogger(__name__)


class ServerWebSocketClient:
    """WebSocket client for a single server."""
    
    def __init__(self, server_id: str, ws_url: str, api_key: str):
        self.server_id = server_id
        self.ws_url = ws_url
        self.api_key = api_key
        self.ws: Optional[WebSocketClientProtocol] = None
        self.running = False
        self.reconnect_delay = 5
        self.max_reconnect_delay = 60
        self.event_handler: Optional[Callable] = None
    
    def set_event_handler(self, handler: Callable):
        """Set the handler function for incoming events."""
        self.event_handler = handler
    
    async def start(self):
        """Start the WebSocket client with auto-reconnect."""
        self.running = True
        asyncio.create_task(self._connect_loop())
        logger.info(f"WebSocket client started for server {self.server_id}")
    
    async def stop(self):
        """Stop the WebSocket client."""
        self.running = False
        if self.ws:
            try:
                await self.ws.close()
            except:
                pass
        logger.info(f"WebSocket client stopped for server {self.server_id}")
    
    async def _connect_loop(self):
        """Main connection loop with auto-reconnect."""
        current_delay = self.reconnect_delay
        
        while self.running:
            try:
                await self._connect()
                # Reset delay on successful connection
                current_delay = self.reconnect_delay
            except Exception as e:
                logger.error(f"WebSocket connection error for {self.server_id}: {type(e).__name__}: {e}")
                
                if not self.running:
                    break
                
                logger.info(f"Reconnecting to {self.server_id} in {current_delay} seconds...")
                await asyncio.sleep(current_delay)
                
                # Exponential backoff
                current_delay = min(current_delay * 2, self.max_reconnect_delay)
    
    async def _connect(self):
        """Connect to WebSocket server and handle messages."""
        try:
            logger.info(f"Attempting to connect to {self.ws_url}")
            async with websockets.connect(
                self.ws_url,
                ping_interval=30,
                ping_timeout=10,
                open_timeout=30,
                close_timeout=10
            ) as websocket:
                logger.info(f"WebSocket connection established to {self.ws_url}")
                self.ws = websocket
                
                # Send authentication
                auth_message = json.dumps({'api_key': self.api_key})
                await websocket.send(auth_message)
                
                # Wait for auth response
                response = await websocket.recv()
                auth_result = json.loads(response)
                
                if auth_result.get('type') == 'auth_error':
                    logger.error(f"Authentication failed for {self.server_id}: {auth_result.get('message')}")
                    await storage.update_server_status(self.server_id, "offline")
                    return
                
                logger.info(f"Connected to agent WebSocket for server {self.server_id}")
                await storage.update_server_status(self.server_id, "online")
                
                # Receive and process messages
                async for message in websocket:
                    await self._handle_message(message)
                
        except websockets.exceptions.WebSocketException as e:
            logger.error(f"WebSocket error for {self.server_id}: {type(e).__name__}: {e}")
            await storage.update_server_status(self.server_id, "offline")
            raise
        except Exception as e:
            logger.error(f"Connection error for {self.server_id}: {type(e).__name__}: {e}")
            await storage.update_server_status(self.server_id, "offline")
            raise
    
    async def _handle_message(self, message: str):
        """Handle incoming WebSocket message."""
        try:
            event = json.loads(message)
            # Add server_id to event
            event['server_id'] = self.server_id
            
            logger.debug(f"Received event from {self.server_id}: {event.get('type', 'unknown')}")
            
            if self.event_handler:
                await self.event_handler(event)
        
        except json.JSONDecodeError as e:
            logger.error(f"Failed to decode WebSocket message from {self.server_id}: {e}")
        except Exception as e:
            logger.error(f"Error handling WebSocket message from {self.server_id}: {e}")


class MultiWebSocketClient:
    """Manager for multiple WebSocket clients (one per server)."""
    
    def __init__(self):
        self.clients: Dict[str, ServerWebSocketClient] = {}
        self.running = False
        self.event_handler: Optional[Callable] = None
    
    def set_event_handler(self, handler: Callable):
        """Set the handler function for incoming events."""
        self.event_handler = handler
    
    async def start(self):
        """Start WebSocket clients for all servers."""
        self.running = True
        await self._sync_clients()
        
        # Periodically check for new/removed servers
        asyncio.create_task(self._sync_loop())
        
        logger.info("Multi-WebSocket client manager started")
    
    async def stop(self):
        """Stop all WebSocket clients."""
        self.running = False
        
        for client in self.clients.values():
            await client.stop()
        
        self.clients.clear()
        logger.info("Multi-WebSocket client manager stopped")
    
    async def _sync_loop(self):
        """Periodically sync clients with server list."""
        while self.running:
            await asyncio.sleep(30)  # Check every 30 seconds
            await self._sync_clients()
    
    async def _sync_clients(self):
        """Sync WebSocket clients with current server list."""
        servers = storage.get_all_servers()
        current_server_ids = set(servers.keys())
        active_client_ids = set(self.clients.keys())
        
        # Remove clients for deleted servers
        for server_id in active_client_ids - current_server_ids:
            logger.info(f"Removing WebSocket client for deleted server: {server_id}")
            await self.clients[server_id].stop()
            del self.clients[server_id]
        
        # Add clients for new servers
        for server_id in current_server_ids - active_client_ids:
            server = servers[server_id]
            logger.info(f"Adding WebSocket client for new server: {server['name']} ({server_id})")
            
            client = ServerWebSocketClient(
                server_id=server_id,
                ws_url=server['ws_url'],
                api_key=server['api_key']
            )
            
            if self.event_handler:
                client.set_event_handler(self.event_handler)
            
            self.clients[server_id] = client
            await client.start()
    
    async def add_server(self, server_id: str):
        """Manually trigger adding a client for a new server."""
        await self._sync_clients()
    
    async def remove_server(self, server_id: str):
        """Manually trigger removing a client for a deleted server."""
        if server_id in self.clients:
            await self.clients[server_id].stop()
            del self.clients[server_id]


# Singleton instance
ws_client = MultiWebSocketClient()
