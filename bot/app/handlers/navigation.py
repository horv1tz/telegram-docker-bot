from aiogram import Router, F
from aiogram.types import CallbackQuery
from ..storage import storage
from ..multi_agent_client import multi_client
from ..keyboards import (
    get_servers_keyboard,
    get_containers_keyboard,
    get_container_actions_keyboard,
    get_remove_confirmation_keyboard
)
import logging

logger = logging.getLogger(__name__)

router = Router()


@router.callback_query(F.data.startswith("server:"))
async def callback_server_selected(callback: CallbackQuery):
    """Handle server selection - show containers."""
    server_id = callback.data.split(":", 1)[1]
    
    server = storage.get_server(server_id)
    if not server:
        await callback.answer("❌ Сервер не найден", show_alert=True)
        return
    
    await callback.answer("⏳ Загружаю контейнеры...")
    
    try:
        containers = await multi_client.list_containers(server_id)
        
        if containers is None:
            await callback.message.edit_text(
                f"❌ Не удалось подключиться к серверу '{server['name']}'\n\n"
                "Проверьте доступность сервера."
            )
            await storage.update_server_status(server_id, "offline")
            return
        
        await storage.update_server_status(server_id, "online")
        
        if not containers:
            await callback.message.edit_text(
                f"📡 {server['name']}\n\n"
                f"📦 Контейнеров не найдено",
                reply_markup=get_containers_keyboard(server_id, [])
            )
            return
        
        text = f"📡 {server['name']}\n\n📦 Контейнеры ({len(containers)})\n\nВыберите контейнер:"
        keyboard = get_containers_keyboard(server_id, containers)
        
        await callback.message.edit_text(text, reply_markup=keyboard)
    
    except Exception as e:
        logger.error(f"Error fetching containers: {e}")
        await callback.answer(f"❌ Ошибка: {str(e)}", show_alert=True)


@router.callback_query(F.data.startswith("container:"))
async def callback_container_selected(callback: CallbackQuery):
    """Handle container selection - show actions menu."""
    parts = callback.data.split(":")
    if len(parts) < 3:
        await callback.answer("❌ Неверный формат данных", show_alert=True)
        return
    
    server_id = parts[1]
    container_id = parts[2]
    
    server = storage.get_server(server_id)
    if not server:
        await callback.answer("❌ Сервер не найден", show_alert=True)
        return
    
    try:
        container = await multi_client.get_container(server_id, container_id)
        
        if not container:
            await callback.answer("❌ Контейнер не найден", show_alert=True)
            return
        
        status_emoji = "✅" if container['status'] == 'running' else "⏸️"
        
        text = (
            f"📡 {server['name']}\n"
            f"{status_emoji} Контейнер: {container['name']}\n"
            f"🆔 ID: {container['id']}\n"
            f"🖼️ Image: {container['image']}\n"
            f"📊 Статус: {container['status']}\n"
            f"📅 Создан: {container['created'][:19]}\n\n"
            f"Выберите действие:"
        )
        
        keyboard = get_container_actions_keyboard(server_id, container_id, container['status'])
        
        await callback.message.edit_text(text, reply_markup=keyboard)
        await callback.answer()
    
    except Exception as e:
        logger.error(f"Error fetching container info: {e}")
        await callback.answer(f"❌ Ошибка: {str(e)}", show_alert=True)


@router.callback_query(F.data.startswith("action:"))
async def callback_container_action(callback: CallbackQuery):
    """Handle container actions."""
    parts = callback.data.split(":")
    if len(parts) < 4:
        await callback.answer("❌ Неверный формат данных", show_alert=True)
        return
    
    server_id = parts[1]
    container_id = parts[2]
    action = parts[3]
    
    server = storage.get_server(server_id)
    if not server:
        await callback.answer("❌ Сервер не найден", show_alert=True)
        return
    
    try:
        if action == "start":
            await callback.answer("⏳ Запускаю контейнер...")
            result = await multi_client.start_container(server_id, container_id)
            if result:
                await callback.answer("✅ Контейнер запущен", show_alert=True)
            else:
                await callback.answer("❌ Ошибка при запуске", show_alert=True)
                return
        
        elif action == "stop":
            await callback.answer("⏳ Останавливаю контейнер...")
            result = await multi_client.stop_container(server_id, container_id)
            if result:
                await callback.answer("✅ Контейнер остановлен", show_alert=True)
            else:
                await callback.answer("❌ Ошибка при остановке", show_alert=True)
                return
        
        elif action == "restart":
            await callback.answer("⏳ Перезапускаю контейнер...")
            result = await multi_client.restart_container(server_id, container_id)
            if result:
                await callback.answer("✅ Контейнер перезапущен", show_alert=True)
            else:
                await callback.answer("❌ Ошибка при перезапуске", show_alert=True)
                return
        
        elif action == "logs":
            logs_data = await multi_client.get_logs(server_id, container_id, tail=50)
            
            if not logs_data:
                await callback.answer("❌ Не удалось получить логи", show_alert=True)
                return
            
            logs = logs_data.get('logs', '')
            
            if not logs.strip():
                await callback.answer("📋 Логи пусты", show_alert=True)
                return
            
            max_length = 4000
            if len(logs) > max_length:
                logs = logs[-max_length:]
                logs = "...(показаны последние строки)\n\n" + logs
            
            await callback.message.answer(f"📋 Логи:\n\n```\n{logs}\n```", parse_mode="Markdown")
            await callback.answer()
            return
        
        elif action == "stats":
            stats = await multi_client.get_stats(server_id, container_id)
            
            if not stats:
                await callback.answer("❌ Не удалось получить статистику", show_alert=True)
                return
            
            text = (
                f"📊 Статистика контейнера:\n\n"
                f"💻 CPU: {stats['cpu_percent']}%\n"
                f"🧠 RAM: {stats['memory_usage_mb']:.2f} MB / {stats['memory_limit_mb']:.2f} MB ({stats['memory_percent']:.2f}%)\n"
                f"📡 Network RX: {stats['network_rx_mb']:.2f} MB\n"
                f"📡 Network TX: {stats['network_tx_mb']:.2f} MB"
            )
            
            await callback.message.answer(text)
            await callback.answer()
            return
        
        elif action == "remove_confirm":
            container = await multi_client.get_container(server_id, container_id)
            if not container:
                await callback.answer("❌ Контейнер не найден", show_alert=True)
                return
            
            text = (
                f"⚠️ Вы уверены, что хотите удалить контейнер?\n\n"
                f"Контейнер: {container['name']}\n"
                f"ID: {container['id']}\n\n"
                f"Это действие нельзя отменить!"
            )
            
            keyboard = get_remove_confirmation_keyboard(server_id, container_id)
            await callback.message.edit_text(text, reply_markup=keyboard)
            await callback.answer()
            return
        
        elif action == "remove":
            await callback.answer("⏳ Удаляю контейнер...")
            result = await multi_client.remove_container(server_id, container_id, force=True)
            
            if result:
                await callback.message.edit_text("✅ Контейнер успешно удален!")
                await callback.answer("✅ Контейнер удален", show_alert=True)
                return
            else:
                await callback.answer("❌ Ошибка при удалении", show_alert=True)
                return
        
        # Refresh container info after action
        container = await multi_client.get_container(server_id, container_id)
        if container:
            keyboard = get_container_actions_keyboard(server_id, container_id, container['status'])
            
            # Update message text to reflect new status
            status_emoji = "✅" if container['status'] == 'running' else "⏸️"
            text = (
                f"📡 {server['name']}\n"
                f"{status_emoji} Контейнер: {container['name']}\n"
                f"🆔 ID: {container['id']}\n"
                f"🖼️ Image: {container['image']}\n"
                f"📊 Статус: {container['status']}\n"
                f"📅 Создан: {container['created'][:19]}\n\n"
                f"Выберите действие:"
            )
            await callback.message.edit_text(text, reply_markup=keyboard)
    
    except Exception as e:
        logger.error(f"Error performing action {action}: {e}")
        await callback.answer(f"❌ Ошибка: {str(e)}", show_alert=True)


@router.callback_query(F.data.startswith("back:"))
async def callback_back_navigation(callback: CallbackQuery):
    """Handle back button navigation."""
    parts = callback.data.split(":")
    destination = parts[1]
    
    if destination == "servers":
        # Back to servers list
        servers = storage.get_servers_list()
        
        if not servers:
            await callback.message.edit_text(
                "📡 Нет добавленных серверов\n\n"
                "Добавьте сервер с помощью /addserver или кнопки ниже"
            )
            await callback.answer()
            return
        
        text = f"📡 Серверы ({len(servers)})\n\nВыберите сервер:"
        keyboard = get_servers_keyboard(servers)
        await callback.message.edit_text(text, reply_markup=keyboard)
        await callback.answer()
    
    elif destination == "containers" and len(parts) >= 3:
        # Back to containers list
        server_id = parts[2]
        server = storage.get_server(server_id)
        
        if not server:
            await callback.answer("❌ Сервер не найден", show_alert=True)
            return
        
        containers = await multi_client.list_containers(server_id)
        
        if containers is None:
            await callback.answer("❌ Не удалось загрузить контейнеры", show_alert=True)
            return
        
        text = f"📡 {server['name']}\n\n📦 Контейнеры ({len(containers)})\n\nВыберите контейнер:"
        keyboard = get_containers_keyboard(server_id, containers)
        await callback.message.edit_text(text, reply_markup=keyboard)
        await callback.answer()


@router.callback_query(F.data.startswith("refresh:"))
async def callback_refresh(callback: CallbackQuery):
    """Handle refresh button."""
    parts = callback.data.split(":")
    what = parts[1]
    
    if what == "servers":
        # Refresh servers health status
        await callback.answer("🔄 Обновляю статус серверов...")
        await multi_client.check_all_servers_health()
        
        servers = storage.get_servers_list()
        if servers:
            text = f"📡 Серверы ({len(servers)})\n\nВыберите сервер:"
            keyboard = get_servers_keyboard(servers)
            await callback.message.edit_text(text, reply_markup=keyboard)
        await callback.answer("✅ Обновлено")
    
    elif what == "containers" and len(parts) >= 3:
        server_id = parts[2]
        server = storage.get_server(server_id)
        
        if not server:
            await callback.answer("❌ Сервер не найден", show_alert=True)
            return
        
        await callback.answer("🔄 Обновляю список контейнеров...")
        containers = await multi_client.list_containers(server_id)
        
        if containers is None:
            await callback.answer("❌ Не удалось загрузить контейнеры", show_alert=True)
            return
        
        text = f"📡 {server['name']}\n\n📦 Контейнеры ({len(containers)})\n\nВыберите контейнер:"
        keyboard = get_containers_keyboard(server_id, containers)
        await callback.message.edit_text(text, reply_markup=keyboard)
        await callback.answer("✅ Обновлено")

