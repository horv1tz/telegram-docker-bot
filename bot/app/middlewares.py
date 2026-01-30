from typing import Callable, Dict, Any, Awaitable
from aiogram import BaseMiddleware
from aiogram.types import Message, CallbackQuery
from .config import settings
import logging

logger = logging.getLogger(__name__)


class WhitelistMiddleware(BaseMiddleware):
    """Middleware to check if user is in whitelist."""
    
    def __init__(self):
        super().__init__()
        self.allowed_users = settings.allowed_users_list
        logger.info(f"Whitelist initialized with users: {self.allowed_users}")
    
    async def __call__(
        self,
        handler: Callable[[Message | CallbackQuery, Dict[str, Any]], Awaitable[Any]],
        event: Message | CallbackQuery,
        data: Dict[str, Any]
    ) -> Any:
        user_id = event.from_user.id
        
        if user_id not in self.allowed_users:
            logger.warning(f"Unauthorized access attempt by user {user_id}")
            
            if isinstance(event, Message):
                await event.answer(
                    "❌ У вас нет доступа к этому боту.\n"
                    f"Ваш ID: {user_id}"
                )
            elif isinstance(event, CallbackQuery):
                await event.answer("❌ У вас нет доступа к этому боту.", show_alert=True)
            
            return
        
        return await handler(event, data)

