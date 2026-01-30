import logging
from datetime import datetime
from typing import Dict, Any
from aiogram import Bot
from .config import settings
from .storage import storage

logger = logging.getLogger(__name__)


class NotificationService:
    """Service for formatting and sending notifications."""
    
    def __init__(self, bot: Bot):
        self.bot = bot
        self.allowed_users = settings.allowed_users_list
        # Track periodic updates to avoid spam (only send alerts)
        self.last_periodic = {}
    
    async def handle_event(self, event: Dict[str, Any]):
        """Handle incoming event from agent."""
        event_type = event.get('type')
        server_id = event.get('server_id')
        
        # Get server name
        server_name = "Unknown Server"
        if server_id:
            server = storage.get_server(server_id)
            if server:
                server_name = server['name']
        
        try:
            if event_type == 'status_change':
                await self._handle_status_change(event, server_name)
            elif event_type == 'resource_alert':
                await self._handle_resource_alert(event, server_name)
            elif event_type == 'log_error':
                await self._handle_log_error(event, server_name)
            elif event_type == 'periodic':
                # Don't send periodic updates as notifications (too spammy)
                # They're available via /stats command
                pass
            else:
                logger.warning(f"Unknown event type: {event_type}")
        except Exception as e:
            logger.error(f"Error handling event {event_type}: {e}")
    
    async def _handle_status_change(self, event: Dict[str, Any], server_name: str):
        """Handle container status change event."""
        container = event.get('container', {})
        data = event.get('data', {})
        action = data.get('action')
        exit_code = data.get('exit_code')
        
        # Emoji mapping
        emoji_map = {
            'start': '✅',
            'stop': '⏸️',
            'die': '🔴',
            'restart': '🔄',
            'kill': '❌',
            'pause': '⏸️',
            'unpause': '▶️',
            'create': '🆕',
            'destroy': '💥'
        }
        
        # Action name mapping
        action_map = {
            'start': 'запущен',
            'stop': 'остановлен',
            'die': 'завершился',
            'restart': 'перезапущен',
            'kill': 'убит',
            'pause': 'приостановлен',
            'unpause': 'возобновлен',
            'create': 'создан',
            'destroy': 'удален'
        }
        
        emoji = emoji_map.get(action, '📦')
        action_text = action_map.get(action, action)
        
        timestamp = event.get('timestamp', '')
        time_str = timestamp[11:19] if len(timestamp) > 19 else ''
        
        message = (
            f"{emoji} <b>Контейнер {action_text}</b>\n\n"
            f"📡 Сервер: <b>{server_name}</b>\n"
            f"Имя: <code>{container.get('name')}</code>\n"
            f"ID: <code>{container.get('id')}</code>\n"
        )
        
        if exit_code is not None:
            message += f"Код выхода: {exit_code}\n"
        
        if time_str:
            message += f"Время: {time_str}"
        
        await self._send_to_all_users(message)
    
    async def _handle_resource_alert(self, event: Dict[str, Any], server_name: str):
        """Handle resource alert event."""
        container = event.get('container', {})
        data = event.get('data', {})
        
        alerts = data.get('alerts', [])
        
        message = (
            f"⚠️ <b>Высокая нагрузка на ресурсы</b>\n\n"
            f"📡 Сервер: <b>{server_name}</b>\n"
            f"Контейнер: <code>{container.get('name')}</code>\n"
            f"ID: <code>{container.get('id')}</code>\n\n"
        )
        
        message += "\n".join(f"• {alert}" for alert in alerts)
        
        await self._send_to_all_users(message)
    
    async def _handle_log_error(self, event: Dict[str, Any], server_name: str):
        """Handle log error event."""
        container = event.get('container', {})
        data = event.get('data', {})
        log_line = data.get('log_line', '')
        
        # Escape HTML special characters
        log_line = log_line.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
        
        timestamp = event.get('timestamp', '')
        time_str = timestamp[11:19] if len(timestamp) > 19 else ''
        
        message = (
            f"🔴 <b>Ошибка в логах</b>\n\n"
            f"📡 Сервер: <b>{server_name}</b>\n"
            f"Контейнер: <code>{container.get('name')}</code>\n"
            f"ID: <code>{container.get('id')}</code>\n"
        )
        
        if time_str:
            message += f"Время: {time_str}\n"
        
        message += f"\n<pre>{log_line}</pre>"
        
        await self._send_to_all_users(message)
    
    async def _send_to_all_users(self, message: str):
        """Send message to all allowed users."""
        for user_id in self.allowed_users:
            try:
                await self.bot.send_message(
                    chat_id=user_id,
                    text=message,
                    parse_mode="HTML"
                )
            except Exception as e:
                logger.error(f"Error sending notification to user {user_id}: {e}")
