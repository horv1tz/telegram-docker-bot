import hashlib
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from ..storage import storage
from ..multi_agent_client import multi_client
from ..states import AddServerStates
from ..keyboards import get_cancel_keyboard, get_servers_keyboard
import logging

logger = logging.getLogger(__name__)

router = Router()


@router.message(Command("addserver"))
async def cmd_add_server(message: Message, state: FSMContext):
    """Start server addition process."""
    await state.set_state(AddServerStates.waiting_for_name)
    await message.answer(
        "📡 Добавление нового сервера\n\n"
        "Шаг 1/4: Введите имя сервера\n"
        "(например: Production Server)",
        reply_markup=get_cancel_keyboard()
    )


@router.message(AddServerStates.waiting_for_name)
async def process_server_name(message: Message, state: FSMContext):
    """Process server name input."""
    name = message.text.strip()
    
    if len(name) < 2:
        await message.answer("❌ Имя слишком короткое. Введите имя сервера (минимум 2 символа):")
        return
    
    await state.update_data(name=name)
    await state.set_state(AddServerStates.waiting_for_url)
    await message.answer(
        f"✅ Имя: {name}\n\n"
        "Шаг 2/4: Введите URL агента\n"
        "(например: http://192.168.1.100:8080)",
        reply_markup=get_cancel_keyboard()
    )


@router.message(AddServerStates.waiting_for_url)
async def process_server_url(message: Message, state: FSMContext):
    """Process server URL input."""
    url = message.text.strip()
    
    if not url.startswith(('http://', 'https://')):
        await message.answer("❌ URL должен начинаться с http:// или https://\nВведите URL агента:")
        return
    
    await state.update_data(url=url)
    await state.set_state(AddServerStates.waiting_for_ws_url)
    
    # Suggest WebSocket URL based on HTTP URL
    ws_url = url.replace('http://', 'ws://').replace('https://', 'wss://').replace(':8080', ':8081')
    
    await message.answer(
        f"✅ URL: {url}\n\n"
        f"Шаг 3/4: Введите WebSocket URL\n"
        f"(предложение: {ws_url})",
        reply_markup=get_cancel_keyboard()
    )


@router.message(AddServerStates.waiting_for_ws_url)
async def process_server_ws_url(message: Message, state: FSMContext):
    """Process server WebSocket URL input."""
    ws_url = message.text.strip()
    
    if not ws_url.startswith(('ws://', 'wss://')):
        await message.answer("❌ WebSocket URL должен начинаться с ws:// или wss://\nВведите WebSocket URL:")
        return
    
    await state.update_data(ws_url=ws_url)
    await state.set_state(AddServerStates.waiting_for_api_key)
    await message.answer(
        f"✅ WebSocket URL: {ws_url}\n\n"
        "Шаг 4/4: Введите API ключ\n"
        "(ключ из .env файла агента: AGENT_API_KEY)",
        reply_markup=get_cancel_keyboard()
    )


@router.message(AddServerStates.waiting_for_api_key)
async def process_server_api_key(message: Message, state: FSMContext):
    """Process server API key and test connection."""
    api_key = message.text.strip()
    
    if len(api_key) < 8:
        await message.answer("❌ API ключ слишком короткий. Введите API ключ:")
        return
    
    await state.update_data(api_key=api_key)
    data = await state.get_data()
    
    # Test connection
    test_msg = await message.answer("🔍 Проверка подключения к серверу...")
    
    is_connected = await multi_client.test_connection(data['url'], api_key)
    
    if not is_connected:
        await test_msg.edit_text(
            "❌ Не удалось подключиться к серверу!\n\n"
            "Проверьте:\n"
            "• Доступен ли сервер\n"
            "• Правильность URL\n"
            "• Правильность API ключа\n\n"
            "Попробуйте еще раз или отмените добавление.",
            reply_markup=get_cancel_keyboard()
        )
        await state.set_state(AddServerStates.waiting_for_api_key)
        return
    
    # Generate server ID
    server_id = hashlib.md5(f"{data['name']}{data['url']}".encode()).hexdigest()[:12]
    
    # Save server
    success = await storage.add_server(
        server_id=server_id,
        name=data['name'],
        url=data['url'],
        ws_url=data['ws_url'],
        api_key=api_key,
        added_by=message.from_user.id
    )
    
    if success:
        await storage.update_server_status(server_id, "online")
        await test_msg.edit_text(
            f"✅ Сервер успешно добавлен!\n\n"
            f"📡 {data['name']}\n"
            f"🌐 {data['url']}\n"
            f"🆔 {server_id}"
        )
    else:
        await test_msg.edit_text("❌ Ошибка при сохранении сервера. Попробуйте позже.")
    
    await state.clear()


@router.callback_query(F.data == "addserver")
async def callback_add_server(callback: CallbackQuery, state: FSMContext):
    """Handle add server button from inline keyboard."""
    await state.set_state(AddServerStates.waiting_for_name)
    await callback.message.answer(
        "📡 Добавление нового сервера\n\n"
        "Шаг 1/4: Введите имя сервера\n"
        "(например: Production Server)",
        reply_markup=get_cancel_keyboard()
    )
    await callback.answer()


@router.callback_query(F.data.startswith("removeserver:"))
async def callback_remove_server(callback: CallbackQuery):
    """Handle server removal."""
    server_id = callback.data.split(":", 1)[1]
    
    server = storage.get_server(server_id)
    if not server:
        await callback.answer("❌ Сервер не найден", show_alert=True)
        return
    
    # Check if user is the one who added the server
    if server.get("added_by") != callback.from_user.id:
        await callback.answer("❌ Вы можете удалять только свои серверы", show_alert=True)
        return
    
    success = await storage.remove_server(server_id)
    multi_client.remove_client(server_id)
    
    if success:
        await callback.answer(f"✅ Сервер '{server['name']}' удален", show_alert=True)
        
        # Show updated servers list
        servers = storage.get_servers_list()
        if servers:
            text = f"📡 Серверы ({len(servers)})\n\nВыберите сервер:"
            keyboard = get_servers_keyboard(servers)
            await callback.message.edit_text(text, reply_markup=keyboard)
        else:
            await callback.message.edit_text(
                "📡 Нет добавленных серверов\n\n"
                "Добавьте сервер с помощью /addserver"
            )
    else:
        await callback.answer("❌ Ошибка при удалении сервера", show_alert=True)


@router.callback_query(F.data == "cancel")
async def callback_cancel(callback: CallbackQuery, state: FSMContext):
    """Cancel current operation."""
    await state.clear()
    await callback.message.edit_text("❌ Операция отменена")
    await callback.answer()

