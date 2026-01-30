from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from typing import List, Dict, Any


def get_servers_keyboard(servers: List[Dict[str, Any]]) -> InlineKeyboardMarkup:
    """Create keyboard with list of servers."""
    buttons = []
    
    for server in servers:
        status_emoji = "✅" if server.get('status') == 'online' else "⚠️" if server.get('status') == 'offline' else "❓"
        button_text = f"{status_emoji} {server['name']}"
        buttons.append([InlineKeyboardButton(
            text=button_text,
            callback_data=f"server:{server['id']}"
        )])
    
    # Add server button
    buttons.append([InlineKeyboardButton(text="➕ Добавить сервер", callback_data="addserver")])
    
    # Refresh button
    buttons.append([InlineKeyboardButton(text="🔄 Обновить", callback_data="refresh:servers")])
    
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def get_containers_keyboard(server_id: str, containers: List[Dict[str, Any]]) -> InlineKeyboardMarkup:
    """Create keyboard with list of containers for a server."""
    buttons = []
    
    for container in containers:
        status_emoji = "✅" if container['status'] == 'running' else "⏸️"
        button_text = f"{status_emoji} {container['name']}"
        buttons.append([InlineKeyboardButton(
            text=button_text,
            callback_data=f"container:{server_id}:{container['id']}"
        )])
    
    # Back and refresh buttons
    buttons.append([
        InlineKeyboardButton(text="◀️ Назад к серверам", callback_data="back:servers"),
        InlineKeyboardButton(text="🔄 Обновить", callback_data=f"refresh:containers:{server_id}")
    ])
    
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def get_container_actions_keyboard(server_id: str, container_id: str, status: str) -> InlineKeyboardMarkup:
    """Create keyboard with container actions."""
    buttons = []
    
    # Start/Stop/Restart buttons based on status
    if status == 'running':
        buttons.append([
            InlineKeyboardButton(text="⏸️ Остановить", callback_data=f"action:{server_id}:{container_id}:stop"),
            InlineKeyboardButton(text="🔄 Перезапустить", callback_data=f"action:{server_id}:{container_id}:restart")
        ])
    else:
        buttons.append([
            InlineKeyboardButton(text="▶️ Запустить", callback_data=f"action:{server_id}:{container_id}:start")
        ])
    
    # Logs and Stats
    buttons.append([
        InlineKeyboardButton(text="📋 Логи", callback_data=f"action:{server_id}:{container_id}:logs"),
        InlineKeyboardButton(text="📊 Статистика", callback_data=f"action:{server_id}:{container_id}:stats")
    ])
    
    # Remove
    buttons.append([
        InlineKeyboardButton(text="🗑️ Удалить", callback_data=f"action:{server_id}:{container_id}:remove_confirm")
    ])
    
    # Back button
    buttons.append([
        InlineKeyboardButton(text="◀️ Назад к контейнерам", callback_data=f"back:containers:{server_id}")
    ])
    
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def get_remove_confirmation_keyboard(server_id: str, container_id: str) -> InlineKeyboardMarkup:
    """Create confirmation keyboard for container removal."""
    buttons = [
        [
            InlineKeyboardButton(text="✅ Да, удалить", callback_data=f"action:{server_id}:{container_id}:remove"),
            InlineKeyboardButton(text="❌ Отмена", callback_data=f"container:{server_id}:{container_id}")
        ]
    ]
    
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def get_server_management_keyboard(server_id: str) -> InlineKeyboardMarkup:
    """Create keyboard for server management."""
    buttons = [
        [
            InlineKeyboardButton(text="📋 Контейнеры", callback_data=f"server:{server_id}"),
            InlineKeyboardButton(text="🗑️ Удалить сервер", callback_data=f"removeserver:{server_id}")
        ],
        [
            InlineKeyboardButton(text="◀️ Назад", callback_data="back:servers")
        ]
    ]
    
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def get_cancel_keyboard() -> InlineKeyboardMarkup:
    """Create cancel button for FSM."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="❌ Отмена", callback_data="cancel")]
    ])
