import asyncio
import logging
import os
import hashlib
from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from .config import settings
from .middlewares import WhitelistMiddleware
from .handlers import get_router
from .ws_client import ws_client
from .notifications import NotificationService
from .storage import storage
from .multi_agent_client import multi_client

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


async def initialize_default_server():
    """Initialize default server from environment if no servers exist."""
    servers = storage.get_all_servers()
    
    if not servers:
        logger.info("No servers found, initializing default server from environment...")
        
        # Generate server ID based on URL
        default_url = os.getenv('AGENT_URL', 'http://agent:8080')
        server_id = hashlib.md5(f"default{default_url}".encode()).hexdigest()[:12]
        
        await storage.add_server(
            server_id=server_id,
            name="Local Agent",
            url=default_url,
            ws_url=os.getenv('AGENT_WS_URL', 'ws://agent:8081'),
            api_key=os.getenv('AGENT_API_KEY', ''),
            added_by=0  # System
        )
        
        logger.info(f"Default server 'Local Agent' added with ID: {server_id}")


async def main():
    """Main function to start the bot."""
    # Initialize default server
    await initialize_default_server()
    
    # Initialize bot and dispatcher
    bot = Bot(token=settings.telegram_bot_token, parse_mode=ParseMode.HTML)
    storage_fsm = MemoryStorage()
    dp = Dispatcher(storage=storage_fsm)
    
    # Register middlewares
    dp.message.middleware(WhitelistMiddleware())
    dp.callback_query.middleware(WhitelistMiddleware())
    
    # Register handlers
    dp.include_router(get_router())
    
    # Check all servers health
    logger.info("Checking servers health...")
    await multi_client.check_all_servers_health()
    
    # Initialize notification service
    notification_service = NotificationService(bot)
    
    # Set up WebSocket client event handler
    ws_client.set_event_handler(notification_service.handle_event)
    
    # Start WebSocket client for push notifications
    logger.info("Starting WebSocket client for push notifications...")
    await ws_client.start()
    
    # Start polling
    logger.info("Starting bot polling...")
    try:
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        # Cleanup
        await ws_client.stop()
        await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")
