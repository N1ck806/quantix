"""FSM states used by the linking flow."""
from aiogram.fsm.state import State, StatesGroup


class LinkStates(StatesGroup):
    waiting_phone = State()
