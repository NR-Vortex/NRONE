from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

def back_keyboard(callback_data: str):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔙 بازگشت", callback_data=callback_data)]
    ])
