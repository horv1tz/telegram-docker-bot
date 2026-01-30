import asyncio
import aiohttp
import logging
from typing import Dict, Optional, Any, List
from .storage import storage

logger = logging.getLogger(__name__)


class AgentClientWrapper:
    """Wrapper for individual agent client."""
    
    def __init__(self, server_id: str, url: str, api_key: str):
        self.server_id = server_id
        self.base_url = url.rstrip('/')
        self.api_key = api_key
        self.headers = {
            "X-API-Key": self.api_key,
            "Content-Type": "application/json"
        }
    
    async def _request(self, method: str, endpoint: str, **kwargs) -> Optional[Any]:
        """Make HTTP request to agent API."""
        url = f"{self.base_url}/api/v1{endpoint}"
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.request(
                    method,
                    url,
                    headers=self.headers,
                    timeout=aiohttp.ClientTimeout(total=30),
                    **kwargs
                ) as response:
                    if response.status == 404:
                        return None
                    
                    response.raise_for_status()
                    return await response.json()
        except aiohttp.ClientError as e:
            logger.error(f"Agent API request failed for {self.server_id}: {e}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error in agent request: {e}")
            return None
    
    async def list_containers(self) -> Optional[List[Dict[str, Any]]]:
        """Get list of all containers."""
        return await self._request("GET", "/containers")
    
    async def get_container(self, container_id: str) -> Optional[Dict[str, Any]]:
        """Get detailed information about a container."""
        return await self._request("GET", f"/containers/{container_id}")
    
    async def start_container(self, container_id: str) -> Optional[Dict[str, str]]:
        """Start a container."""
        return await self._request("POST", f"/containers/{container_id}/start")
    
    async def stop_container(self, container_id: str) -> Optional[Dict[str, str]]:
        """Stop a container."""
        return await self._request("POST", f"/containers/{container_id}/stop")
    
    async def restart_container(self, container_id: str) -> Optional[Dict[str, str]]:
        """Restart a container."""
        return await self._request("POST", f"/containers/{container_id}/restart")
    
    async def remove_container(self, container_id: str, force: bool = False) -> Optional[Dict[str, str]]:
        """Remove a container."""
        params = {"force": str(force).lower()}
        return await self._request("DELETE", f"/containers/{container_id}", params=params)
    
    async def get_logs(self, container_id: str, tail: int = 100) -> Optional[Dict[str, str]]:
        """Get container logs."""
        params = {"tail": tail}
        return await self._request("GET", f"/containers/{container_id}/logs", params=params)
    
    async def get_stats(self, container_id: str) -> Optional[Dict[str, Any]]:
        """Get container resource usage statistics."""
        return await self._request("GET", f"/containers/{container_id}/stats")
    
    async def health_check(self) -> bool:
        """Check if agent is healthy."""
        try:
            url = f"{self.base_url}/health"
            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=aiohttp.ClientTimeout(total=5)) as response:
                    return response.status == 200
        except Exception as e:
            logger.error(f"Health check failed for {self.server_id}: {e}")
            return False


class MultiAgentClient:
    """Manager for multiple agent clients."""
    
    def __init__(self):
        self.clients: Dict[str, AgentClientWrapper] = {}
    
    def _get_or_create_client(self, server_id: str) -> Optional[AgentClientWrapper]:
        """Get existing client or create new one."""
        if server_id not in self.clients:
            server = storage.get_server(server_id)
            if not server:
                logger.error(f"Server {server_id} not found in storage")
                return None
            
            self.clients[server_id] = AgentClientWrapper(
                server_id=server_id,
                url=server["url"],
                api_key=server["api_key"]
            )
        
        return self.clients[server_id]
    
    async def get_client(self, server_id: str) -> Optional[AgentClientWrapper]:
        """Get client for specific server."""
        return self._get_or_create_client(server_id)
    
    async def list_containers(self, server_id: str) -> Optional[List[Dict[str, Any]]]:
        """Get list of containers from specific server."""
        client = await self.get_client(server_id)
        if not client:
            return None
        return await client.list_containers()
    
    async def get_container(self, server_id: str, container_id: str) -> Optional[Dict[str, Any]]:
        """Get container info from specific server."""
        client = await self.get_client(server_id)
        if not client:
            return None
        return await client.get_container(container_id)
    
    async def start_container(self, server_id: str, container_id: str) -> Optional[Dict[str, str]]:
        """Start container on specific server."""
        client = await self.get_client(server_id)
        if not client:
            return None
        return await client.start_container(container_id)
    
    async def stop_container(self, server_id: str, container_id: str) -> Optional[Dict[str, str]]:
        """Stop container on specific server."""
        client = await self.get_client(server_id)
        if not client:
            return None
        return await client.stop_container(container_id)
    
    async def restart_container(self, server_id: str, container_id: str) -> Optional[Dict[str, str]]:
        """Restart container on specific server."""
        client = await self.get_client(server_id)
        if not client:
            return None
        return await client.restart_container(container_id)
    
    async def remove_container(self, server_id: str, container_id: str, force: bool = False) -> Optional[Dict[str, str]]:
        """Remove container from specific server."""
        client = await self.get_client(server_id)
        if not client:
            return None
        return await client.remove_container(container_id, force)
    
    async def get_logs(self, server_id: str, container_id: str, tail: int = 100) -> Optional[Dict[str, str]]:
        """Get container logs from specific server."""
        client = await self.get_client(server_id)
        if not client:
            return None
        return await client.get_logs(container_id, tail)
    
    async def get_stats(self, server_id: str, container_id: str) -> Optional[Dict[str, Any]]:
        """Get container stats from specific server."""
        client = await self.get_client(server_id)
        if not client:
            return None
        return await client.get_stats(container_id)
    
    async def test_connection(self, url: str, api_key: str) -> bool:
        """Test connection to a new server."""
        try:
            temp_client = AgentClientWrapper("test", url, api_key)
            return await temp_client.health_check()
        except Exception as e:
            logger.error(f"Connection test failed: {e}")
            return False
    
    async def check_all_servers_health(self):
        """Check health of all servers and update statuses."""
        servers = storage.get_all_servers()
        
        for server_id in servers.keys():
            client = await self.get_client(server_id)
            if client:
                is_healthy = await client.health_check()
                status = "online" if is_healthy else "offline"
                await storage.update_server_status(server_id, status)
    
    def remove_client(self, server_id: str):
        """Remove client from cache."""
        if server_id in self.clients:
            del self.clients[server_id]


# Singleton instance
multi_client = MultiAgentClient()

