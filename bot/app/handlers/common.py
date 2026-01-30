from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from ..storage import storage
from ..multi_agent_client import multi_client
from ..keyboards import get_servers_keyboard

router = Router()


@router.message(Command("start"))
async def cmd_start(message: Message):
    """Handle /start command - shows servers list."""
    # Check servers health
    await multi_client.check_all_servers_health()
    
    servers = storage.get_servers_list()
    
    if not servers:
        await message.answer(
            "👋 Добро пожаловать в Docker Management Bot!\n\n"
            "Я помогу вам управлять Docker контейнерами на нескольких серверах.\n\n"
            "📡 У вас пока нет добавленных серверов.\n\n"
            "Используйте /addserver чтобы добавить первый сервер."
        )
        return
    
    text = (
        f"👋 Добро пожаловать в Docker Management Bot!\n\n"
        f"📡 Серверы ({len(servers)})\n\n"
        f"Выберите сервер для управления контейнерами:"
    )
    keyboard = get_servers_keyboard(servers)
    
    await message.answer(text, reply_markup=keyboard)


@router.message(Command("help"))
async def cmd_help(message: Message):
    """Handle /help command."""
    await message.answer(
        "📖 Справка по командам:\n\n"
        "<b>Основные команды:</b>\n"
        "/start - Главное меню со списком серверов\n"
        "/containers - Список серверов и контейнеров\n"
        "/addserver - Добавить новый сервер\n"
        "/help - Показать эту справку\n\n"
        "<b>Навигация:</b>\n"
        "1️⃣ Выберите сервер\n"
        "2️⃣ Выберите контейнер\n"
        "3️⃣ Выберите действие\n\n"
        "<b>Доступные действия:</b>\n"
        "▶️ Запустить\n"
        "⏸️ Остановить\n"
        "🔄 Перезапустить\n"
        "📋 Показать логи\n"
        "📊 Показать статистику\n"
        "🗑️ Удалить контейнер\n\n"
        "<b>Push-уведомления:</b>\n"
        "• Изменение статуса контейнеров\n"
        "• Алерты высокой нагрузки CPU/RAM\n"
        "• Ошибки в логах",
        parse_mode="HTML"
    )

