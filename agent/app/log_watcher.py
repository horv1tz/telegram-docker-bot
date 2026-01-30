import asyncio
import logging
import re
from datetime import datetime
from docker.errors import DockerException, NotFound
from .docker_service import docker_service
from .websocket import ws_server
from .config import settings

logger = logging.getLogger(__name__)


class LogWatcher:
    """Watch container logs for error patterns."""
    
    def __init__(self):
        self.running = False
        self.tasks = {}
        self.error_patterns = [re.compile(pattern, re.IGNORECASE) 
                              for pattern in settings.error_patterns_list]
    
    async def start(self):
        """Start watching logs for all running containers."""
        self.running = True
        asyncio.create_task(self._watch_containers())
        logger.info(f"Log watcher started (patterns: {settings.error_patterns_list})")
    
    async def stop(self):
        """Stop watching logs."""
        self.running = False
        for task in self.tasks.values():
            task.cancel()
        await asyncio.gather(*self.tasks.values(), return_exceptions=True)
        self.tasks.clear()
        logger.info("Log watcher stopped")
    
    async def _watch_containers(self):
        """Monitor which containers are running and watch their logs."""
        while self.running:
            try:
                containers = docker_service.client.containers.list(filters={'status': 'running'})
                current_ids = {c.short_id for c in containers}
                
                # Stop watching containers that are no longer running
                stopped_ids = set(self.tasks.keys()) - current_ids
                for container_id in stopped_ids:
                    self.tasks[container_id].cancel()
                    del self.tasks[container_id]
                
                # Start watching new containers
                new_ids = current_ids - set(self.tasks.keys())
                for container in containers:
                    if container.short_id in new_ids:
                        task = asyncio.create_task(
                            self._watch_container_logs(container)
                        )
                        self.tasks[container.short_id] = task
                
                await asyncio.sleep(10)  # Check for new containers every 10 seconds
                
            except Exception as e:
                logger.error(f"Error in log watcher container monitor: {e}")
                await asyncio.sleep(10)
    
    async def _watch_container_logs(self, container):
        """Watch logs for a specific container."""
        container_id = container.short_id
        container_name = container.name
        
        try:
            logger.info(f"Started watching logs for {container_name}")
            
            # Stream logs
            log_stream = container.logs(stream=True, follow=True, tail=0)
            
            for log_line in log_stream:
                if not self.running:
                    break
                
                try:
                    line = log_line.decode('utf-8', errors='replace').strip()
                    
                    # Check for error patterns
                    for pattern in self.error_patterns:
                        if pattern.search(line):
                            await self._send_log_error(
                                container_id,
                                container_name,
                                line
                            )
                            break  # Only send one alert per line
                            
                except Exception as e:
                    logger.error(f"Error processing log line for {container_name}: {e}")
                    
        except NotFound:
            logger.info(f"Container {container_name} no longer exists")
        except Exception as e:
            logger.error(f"Error watching logs for {container_name}: {e}")
    
    async def _send_log_error(self, container_id: str, container_name: str, log_line: str):
        """Send log error notification."""
        # Truncate very long log lines
        max_length = 500
        if len(log_line) > max_length:
            log_line = log_line[:max_length] + "..."
        
        notification = {
            'type': 'log_error',
            'timestamp': datetime.now().isoformat(),
            'container': {
                'id': container_id,
                'name': container_name
            },
            'data': {
                'log_line': log_line
            }
        }
        
        await ws_server.send_event(notification)
        logger.warning(f"Log error in {container_name}: {log_line[:100]}...")


# Singleton instance
log_watcher = LogWatcher()

