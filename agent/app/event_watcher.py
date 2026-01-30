import asyncio
import logging
from datetime import datetime
from docker.errors import DockerException
from .docker_service import docker_service
from .websocket import ws_server

logger = logging.getLogger(__name__)


class EventWatcher:
    """Watch Docker events and send notifications."""
    
    def __init__(self):
        self.running = False
        self.task = None
    
    async def start(self):
        """Start watching Docker events."""
        self.running = True
        self.task = asyncio.create_task(self._watch_events())
        logger.info("Event watcher started")
    
    async def stop(self):
        """Stop watching Docker events."""
        self.running = False
        if self.task:
            self.task.cancel()
            try:
                await self.task
            except asyncio.CancelledError:
                pass
        logger.info("Event watcher stopped")
    
    async def _watch_events(self):
        """Watch Docker events in a loop."""
        while self.running:
            try:
                # Get events in a thread to avoid blocking
                events = await asyncio.to_thread(docker_service.client.events, decode=True)
                
                for event in events:
                    if not self.running:
                        break
                    
                    await self._process_event(event)
                    
            except DockerException as e:
                logger.error(f"Docker error in event watcher: {e}")
                await asyncio.sleep(5)  # Wait before reconnecting
            except Exception as e:
                logger.error(f"Unexpected error in event watcher: {e}")
                await asyncio.sleep(5)
    
    async def _process_event(self, event: dict):
        """Process a Docker event."""
        try:
            event_type = event.get('Type')
            action = event.get('Action')
            
            # We're interested in container events
            if event_type != 'container':
                return
            
            # Filter relevant actions
            relevant_actions = ['start', 'stop', 'die', 'restart', 'kill', 'pause', 'unpause', 'create', 'destroy']
            if action not in relevant_actions:
                return
            
            actor = event.get('Actor', {})
            attributes = actor.get('Attributes', {})
            container_id = actor.get('ID', '')[:12]
            container_name = attributes.get('name', 'unknown')
            
            # Get exit code for die events
            exit_code = attributes.get('exitCode', '')
            
            # Create event notification
            notification = {
                'type': 'status_change',
                'timestamp': datetime.now().isoformat(),
                'container': {
                    'id': container_id,
                    'name': container_name
                },
                'data': {
                    'action': action,
                    'exit_code': exit_code if exit_code else None
                }
            }
            
            # Send to WebSocket clients
            await ws_server.send_event(notification)
            logger.info(f"Container event: {container_name} - {action}")
            
        except Exception as e:
            logger.error(f"Error processing event: {e}")


# Singleton instance
event_watcher = EventWatcher()

