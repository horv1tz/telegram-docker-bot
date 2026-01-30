from aiogram.fsm.state import State, StatesGroup


class AddServerStates(StatesGroup):
    """States for adding a new server."""
    
    waiting_for_name = State()
    waiting_for_url = State()
    waiting_for_ws_url = State()
    waiting_for_api_key = State()
    confirming = State()

