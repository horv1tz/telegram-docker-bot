import asyncio
import logging
from datetime import datetime
from docker.errors import DockerException, NotFound
from .docker_service import docker_service
from .websocket import ws_server
from .config import settings

logger = logging.getLogger(__name__)


class ResourceMonitor:
    """Monitor container resource usage and send alerts."""
    
    def __init__(self):
        self.running = False
        self.task = None
        self.alert_state = {}  # Track which containers have active alerts
    
    async def start(self):
        """Start monitoring resources."""
        self.running = True
        self.task = asyncio.create_task(self._monitor_loop())
        logger.info(f"Resource monitor started (interval: {settings.monitor_interval}s)")
    
    async def stop(self):
        """Stop monitoring resources."""
        self.running = False
        if self.task:
            self.task.cancel()
            try:
                await self.task
            except asyncio.CancelledError:
                pass
        logger.info("Resource monitor stopped")
    
    async def _monitor_loop(self):
        """Main monitoring loop."""
        while self.running:
            try:
                await self._check_all_containers()
                await asyncio.sleep(settings.monitor_interval)
            except Exception as e:
                logger.error(f"Error in resource monitor loop: {e}")
                await asyncio.sleep(settings.monitor_interval)
    
    async def _check_all_containers(self):
        """Check resource usage for all running containers."""
        try:
            containers = docker_service.client.containers.list(filters={'status': 'running'})
            
            for container in containers:
                await self._check_container(container)
                
        except DockerException as e:
            logger.error(f"Docker error checking containers: {e}")
    
    async def _check_container(self, container):
        """Check resource usage for a single container."""
        try:
            container_id = container.short_id
            container_name = container.name
            
            # Get stats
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
            
            # Calculate memory percentage
            memory_usage = stats['memory_stats'].get('usage', 0)
            memory_limit = stats['memory_stats'].get('limit', 0)
            memory_percent = 0.0
            if memory_limit > 0:
                memory_percent = (memory_usage / memory_limit) * 100.0
            
            # Check thresholds
            alert_key = f"{container_id}_resource"
            cpu_alert = cpu_percent > settings.cpu_threshold
            memory_alert = memory_percent > settings.memory_threshold
            
            if cpu_alert or memory_alert:
                # Only send alert if this is a new alert or periodic update
                if alert_key not in self.alert_state:
                    await self._send_resource_alert(
                        container_id,
                        container_name,
                        cpu_percent,
                        memory_percent,
                        cpu_alert,
                        memory_alert
                    )
                    self.alert_state[alert_key] = True
            else:
                # Clear alert state when resources are back to normal
                if alert_key in self.alert_state:
                    del self.alert_state[alert_key]
            
            # Send periodic update (every monitor cycle)
            await self._send_periodic_update(
                container_id,
                container_name,
                cpu_percent,
                memory_percent
            )
            
        except NotFound:
            # Container was removed
            pass
        except Exception as e:
            logger.error(f"Error checking container {container.name}: {e}")
    
    async def _send_resource_alert(
        self,
        container_id: str,
        container_name: str,
        cpu_percent: float,
        memory_percent: float,
        cpu_alert: bool,
        memory_alert: bool
    ):
        """Send resource alert notification."""
        alert_reasons = []
        if cpu_alert:
            alert_reasons.append(f"CPU: {cpu_percent:.1f}% (порог: {settings.cpu_threshold}%)")
        if memory_alert:
            alert_reasons.append(f"RAM: {memory_percent:.1f}% (порог: {settings.memory_threshold}%)")
        
        notification = {
            'type': 'resource_alert',
            'timestamp': datetime.now().isoformat(),
            'container': {
                'id': container_id,
                'name': container_name
            },
            'data': {
                'cpu_percent': round(cpu_percent, 2),
                'memory_percent': round(memory_percent, 2),
                'cpu_threshold': settings.cpu_threshold,
                'memory_threshold': settings.memory_threshold,
                'alerts': alert_reasons
            }
        }
        
        await ws_server.send_event(notification)
        logger.warning(f"Resource alert for {container_name}: {', '.join(alert_reasons)}")
    
    async def _send_periodic_update(
        self,
        container_id: str,
        container_name: str,
        cpu_percent: float,
        memory_percent: float
    ):
        """Send periodic resource update."""
        notification = {
            'type': 'periodic',
            'timestamp': datetime.now().isoformat(),
            'container': {
                'id': container_id,
                'name': container_name
            },
            'data': {
                'cpu_percent': round(cpu_percent, 2),
                'memory_percent': round(memory_percent, 2)
            }
        }
        
        await ws_server.send_event(notification)


# Singleton instance
resource_monitor = ResourceMonitor()

