from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from ..storage import storage
from ..keyboards import get_servers_keyboard
import logging

logger = logging.getLogger(__name__)

router = Router()


@router.message(Command("containers"))
async def cmd_containers(message: Message):
    """Handle /containers command - now shows servers list."""
    servers = storage.get_servers_list()
    
    if not servers:
        await message.answer(
            "📡 Нет добавленных серверов\n\n"
            "Добавьте сервер с помощью /addserver"
        )
        return
    
    text = f"📡 Серверы ({len(servers)})\n\nВыберите сервер для просмотра контейнеров:"
    keyboard = get_servers_keyboard(servers)
    await message.answer(text, reply_markup=keyboard)


@router.message(Command("logs"))
async def cmd_logs(message: Message):
    """Handle /logs command."""
    await message.answer(
        "📋 Для просмотра логов:\n\n"
        "1. Используйте /containers\n"
        "2. Выберите сервер\n"
        "3. Выберите контейнер\n"
        "4. Нажмите кнопку '📋 Логи'"
    )
