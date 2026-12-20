from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

def broadcast_menu_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✍️ ارسال پیام جدید", callback_data="broadcast_new")],
        [InlineKeyboardButton(text="📨 فوروارد از کانال", callback_data="broadcast_forward")],
        [InlineKeyboardButton(text="🔙 بازگشت به مدیریت", callback_data="admin_panel")],
    ])

def broadcast_confirm_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ تأیید و ارسال به همه", callback_data="broadcast_confirm")],
        [InlineKeyboardButton(text="❌ لغو ارسال", callback_data="broadcast_cancel")],
    ])
