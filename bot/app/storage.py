import json
import asyncio
from typing import Dict, Optional, List
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class ServerStorage:
    """Storage for managing multiple Docker servers."""
    
    def __init__(self, storage_file: str = "servers.json"):
        self.storage_file = storage_file
        self.servers: Dict[str, dict] = {}
        self._lock = asyncio.Lock()
        self._load()
    
    def _load(self):
        """Load servers from file."""
        try:
            with open(self.storage_file, 'r') as f:
                self.servers = json.load(f)
            logger.info(f"Loaded {len(self.servers)} servers from storage")
        except FileNotFoundError:
            logger.info("Storage file not found, starting with empty storage")
            self.servers = {}
        except Exception as e:
            logger.error(f"Error loading storage: {e}")
            self.servers = {}
    
    async def _save(self):
        """Save servers to file."""
        async with self._lock:
            try:
                with open(self.storage_file, 'w') as f:
                    json.dump(self.servers, f, indent=2)
                logger.debug("Servers saved to storage")
            except Exception as e:
                logger.error(f"Error saving storage: {e}")
    
    async def add_server(
        self,
        server_id: str,
        name: str,
        url: str,
        ws_url: str,
        api_key: str,
        added_by: int
    ) -> bool:
        """Add a new server."""
        try:
            self.servers[server_id] = {
                "name": name,
                "url": url,
                "ws_url": ws_url,
                "api_key": api_key,
                "added_by": added_by,
                "added_at": datetime.now().isoformat(),
                "status": "unknown"
            }
            await self._save()
            logger.info(f"Added server: {name} ({server_id})")
            return True
        except Exception as e:
            logger.error(f"Error adding server: {e}")
            return False
    
    async def remove_server(self, server_id: str) -> bool:
        """Remove a server."""
        try:
            if server_id in self.servers:
                server_name = self.servers[server_id].get("name", server_id)
                del self.servers[server_id]
                await self._save()
                logger.info(f"Removed server: {server_name} ({server_id})")
                return True
            return False
        except Exception as e:
            logger.error(f"Error removing server: {e}")
            return False
    
    def get_server(self, server_id: str) -> Optional[dict]:
        """Get server by ID."""
        return self.servers.get(server_id)
    
    def get_all_servers(self) -> Dict[str, dict]:
        """Get all servers."""
        return self.servers.copy()
    
    def get_servers_list(self) -> List[dict]:
        """Get servers as a list with IDs."""
        return [
            {"id": sid, **server}
            for sid, server in self.servers.items()
        ]
    
    async def update_server_status(self, server_id: str, status: str):
        """Update server status (online/offline/error)."""
        if server_id in self.servers:
            self.servers[server_id]["status"] = status
            await self._save()
    
    def get_user_servers(self, user_id: int) -> List[dict]:
        """Get servers added by specific user."""
        return [
            {"id": sid, **server}
            for sid, server in self.servers.items()
            if server.get("added_by") == user_id
        ]


# Singleton instance
storage = ServerStorage()

