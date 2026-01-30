import aiohttp
import logging
from typing import List, Dict, Any, Optional
from .config import settings

logger = logging.getLogger(__name__)


class AgentClient:
    """HTTP client for Docker Agent API."""
    
    def __init__(self):
        self.base_url = settings.agent_url.rstrip('/')
        self.api_key = settings.agent_api_key
        self.headers = {
            "X-API-Key": self.api_key,
            "Content-Type": "application/json"
        }
    
    async def _request(self, method: str, endpoint: str, **kwargs) -> Any:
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
            logger.error(f"Agent API request failed: {e}")
            raise
    
    async def list_containers(self) -> List[Dict[str, Any]]:
        """Get list of all containers."""
        return await self._request("GET", "/containers")
    
    async def get_container(self, container_id: str) -> Optional[Dict[str, Any]]:
        """Get detailed information about a container."""
        return await self._request("GET", f"/containers/{container_id}")
    
    async def start_container(self, container_id: str) -> Dict[str, str]:
        """Start a container."""
        return await self._request("POST", f"/containers/{container_id}/start")
    
    async def stop_container(self, container_id: str) -> Dict[str, str]:
        """Stop a container."""
        return await self._request("POST", f"/containers/{container_id}/stop")
    
    async def restart_container(self, container_id: str) -> Dict[str, str]:
        """Restart a container."""
        return await self._request("POST", f"/containers/{container_id}/restart")
    
    async def remove_container(self, container_id: str, force: bool = False) -> Dict[str, str]:
        """Remove a container."""
        params = {"force": str(force).lower()}
        return await self._request("DELETE", f"/containers/{container_id}", params=params)
    
    async def get_logs(self, container_id: str, tail: int = 100) -> Dict[str, str]:
        """Get container logs."""
        params = {"tail": tail}
        return await self._request("GET", f"/containers/{container_id}/logs", params=params)
    
    async def get_stats(self, container_id: str) -> Dict[str, Any]:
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
            logger.error(f"Health check failed: {e}")
            return False


# Singleton instance
agent_client = AgentClient()

