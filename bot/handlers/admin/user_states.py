
from aiogram.fsm.state import State, StatesGroup


class UserAdminStates(StatesGroup):
    waiting_for_chat_id = State()
    waiting_for_charge_amount = State()
    waiting_for_deduction_amount = State()
