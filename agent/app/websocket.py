import asyncio
import json
import logging
from typing import Set
import websockets
from websockets.server import WebSocketServerProtocol
from .config import settings

logger = logging.getLogger(__name__)


class WebSocketServer:
    """WebSocket server for pushing events to bot."""
    
    def __init__(self):
        self.clients: Set[WebSocketServerProtocol] = set()
        self.server = None
        self._task = None
    
    async def register(self, websocket: WebSocketServerProtocol) -> bool:
        """Register a new client after authentication."""
        try:
            # Wait for authentication message
            auth_message = await asyncio.wait_for(websocket.recv(), timeout=10.0)
            auth_data = json.loads(auth_message)
            
            if auth_data.get('api_key') != settings.agent_api_key:
                await websocket.send(json.dumps({
                    'type': 'auth_error',
                    'message': 'Invalid API key'
                }))
                return False
            
            self.clients.add(websocket)
            await websocket.send(json.dumps({
                'type': 'auth_success',
                'message': 'Connected to Docker Agent'
            }))
            logger.info(f"New client connected. Total clients: {len(self.clients)}")
            return True
            
        except asyncio.TimeoutError:
            logger.warning("Client authentication timeout")
            return False
        except json.JSONDecodeError:
            logger.warning("Invalid JSON in authentication message")
            return False
        except Exception as e:
            logger.error(f"Error during client registration: {e}")
            return False
    
    async def unregister(self, websocket: WebSocketServerProtocol):
        """Unregister a client."""
        self.clients.discard(websocket)
        logger.info(f"Client disconnected. Total clients: {len(self.clients)}")
    
    async def send_event(self, event: dict):
        """Send event to all connected clients."""
        if not self.clients:
            logger.debug("No clients connected to send event")
            return
        
        message = json.dumps(event)
        disconnected_clients = set()
        
        for client in self.clients:
            try:
                await client.send(message)
            except websockets.exceptions.ConnectionClosed:
                disconnected_clients.add(client)
            except Exception as e:
                logger.error(f"Error sending event to client: {e}")
                disconnected_clients.add(client)
        
        # Remove disconnected clients
        for client in disconnected_clients:
            await self.unregister(client)
        
        logger.debug(f"Event sent to {len(self.clients)} clients")
    
    async def handle_client(self, websocket: WebSocketServerProtocol):
        """Handle a client connection."""
        if not await self.register(websocket):
            await websocket.close()
            return
        
        try:
            # Keep connection alive and handle pings
            async for message in websocket:
                try:
                    data = json.loads(message)
                    if data.get('type') == 'ping':
                        await websocket.send(json.dumps({'type': 'pong'}))
                except json.JSONDecodeError:
                    logger.warning("Received invalid JSON from client")
        except websockets.exceptions.ConnectionClosed:
            logger.info("Client connection closed")
        except Exception as e:
            logger.error(f"Error handling client: {e}")
        finally:
            await self.unregister(websocket)
    
    async def start(self):
        """Start the WebSocket server."""
        try:
            self.server = await websockets.serve(
                self.handle_client,
                settings.agent_host,
                settings.ws_port
            )
            logger.info(f"WebSocket server started on {settings.agent_host}:{settings.ws_port}")
        except Exception as e:
            logger.error(f"Failed to start WebSocket server: {e}")
            raise
    
    async def stop(self):
        """Stop the WebSocket server."""
        if self.server:
            self.server.close()
            await self.server.wait_closed()
        logger.info("WebSocket server stopped")


# Singleton instance
ws_server = WebSocketServer()

