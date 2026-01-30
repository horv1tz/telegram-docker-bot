import docker
from docker.errors import DockerException, NotFound, APIError
from typing import List, Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)


class DockerService:
    """Service for interacting with Docker API."""
    
    def __init__(self):
        try:
            self.client = docker.from_env()
            # Test connection
            self.client.ping()
            logger.info("Successfully connected to Docker daemon")
        except DockerException as e:
            logger.error(f"Failed to connect to Docker daemon: {e}")
            raise
    
    def list_containers(self, all_containers: bool = True) -> List[Dict[str, Any]]:
        """List all containers."""
        try:
            containers = self.client.containers.list(all=all_containers)
            return [self._container_to_dict(c) for c in containers]
        except APIError as e:
            logger.error(f"Error listing containers: {e}")
            raise
    
    def get_container(self, container_id: str) -> Dict[str, Any]:
        """Get detailed information about a container."""
        try:
            container = self.client.containers.get(container_id)
            return self._container_to_dict(container, detailed=True)
        except NotFound:
            raise ValueError(f"Container {container_id} not found")
        except APIError as e:
            logger.error(f"Error getting container {container_id}: {e}")
            raise
    
    def start_container(self, container_id: str) -> Dict[str, str]:
        """Start a container."""
        try:
            container = self.client.containers.get(container_id)
            container.start()
            return {"status": "started", "container_id": container_id}
        except NotFound:
            raise ValueError(f"Container {container_id} not found")
        except APIError as e:
            logger.error(f"Error starting container {container_id}: {e}")
            raise
    
    def stop_container(self, container_id: str, timeout: int = 10) -> Dict[str, str]:
        """Stop a container."""
        try:
            container = self.client.containers.get(container_id)
            container.stop(timeout=timeout)
            return {"status": "stopped", "container_id": container_id}
        except NotFound:
            raise ValueError(f"Container {container_id} not found")
        except APIError as e:
            logger.error(f"Error stopping container {container_id}: {e}")
            raise
    
    def restart_container(self, container_id: str, timeout: int = 10) -> Dict[str, str]:
        """Restart a container."""
        try:
            container = self.client.containers.get(container_id)
            container.restart(timeout=timeout)
            return {"status": "restarted", "container_id": container_id}
        except NotFound:
            raise ValueError(f"Container {container_id} not found")
        except APIError as e:
            logger.error(f"Error restarting container {container_id}: {e}")
            raise
    
    def remove_container(self, container_id: str, force: bool = False) -> Dict[str, str]:
        """Remove a container."""
        try:
            container = self.client.containers.get(container_id)
            container.remove(force=force)
            return {"status": "removed", "container_id": container_id}
        except NotFound:
            raise ValueError(f"Container {container_id} not found")
        except APIError as e:
            logger.error(f"Error removing container {container_id}: {e}")
            raise
    
    def get_logs(self, container_id: str, tail: int = 100) -> str:
        """Get container logs."""
        try:
            container = self.client.containers.get(container_id)
            logs = container.logs(tail=tail, timestamps=True)
            return logs.decode('utf-8', errors='replace')
        except NotFound:
            raise ValueError(f"Container {container_id} not found")
        except APIError as e:
            logger.error(f"Error getting logs for container {container_id}: {e}")
            raise
    
    def get_stats(self, container_id: str) -> Dict[str, Any]:
        """Get container resource usage statistics."""
        try:
            container = self.client.containers.get(container_id)
            stats = container.stats(stream=False)
            
            # Calculate CPU percentage
            cpu_delta = stats['cpu_stats']['cpu_usage']['total_usage'] - \
                       stats['precpu_stats']['cpu_usage']['total_usage']
            system_delta = stats['cpu_stats']['system_cpu_usage'] - \
                          stats['precpu_stats']['system_cpu_usage']
            cpu_count = stats['cpu_stats']['online_cpus']
            
            cpu_percent = 0.0
            if system_delta > 0 and cpu_delta > 0:
                cpu_percent = (cpu_delta / system_delta) * cpu_count * 100.0
            
            # Calculate memory usage
            memory_usage = stats['memory_stats'].get('usage', 0)
            memory_limit = stats['memory_stats'].get('limit', 0)
            memory_percent = 0.0
            if memory_limit > 0:
                memory_percent = (memory_usage / memory_limit) * 100.0
            
            return {
                "container_id": container_id,
                "cpu_percent": round(cpu_percent, 2),
                "memory_usage_mb": round(memory_usage / (1024 * 1024), 2),
                "memory_limit_mb": round(memory_limit / (1024 * 1024), 2),
                "memory_percent": round(memory_percent, 2),
                "network_rx_mb": round(
                    sum(net['rx_bytes'] for net in stats.get('networks', {}).values()) / (1024 * 1024), 2
                ),
                "network_tx_mb": round(
                    sum(net['tx_bytes'] for net in stats.get('networks', {}).values()) / (1024 * 1024), 2
                )
            }
        except NotFound:
            raise ValueError(f"Container {container_id} not found")
        except APIError as e:
            logger.error(f"Error getting stats for container {container_id}: {e}")
            raise
    
    def _container_to_dict(self, container, detailed: bool = False) -> Dict[str, Any]:
        """Convert container object to dictionary."""
        container.reload()
        
        base_info = {
            "id": container.short_id,
            "name": container.name,
            "image": container.image.tags[0] if container.image.tags else container.image.short_id,
            "status": container.status,
            "created": container.attrs['Created'],
        }
        
        if detailed:
            base_info.update({
                "ports": container.attrs.get('NetworkSettings', {}).get('Ports', {}),
                "labels": container.labels,
                "state": container.attrs.get('State', {}),
            })
        
        return base_info


# Singleton instance
docker_service = DockerService()

