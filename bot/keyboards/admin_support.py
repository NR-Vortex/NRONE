from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

def support_admin_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➕ افزودن ادمین", callback_data="admin:support:add_admin")],
        [InlineKeyboardButton(text="➖ حذف ادمین", callback_data="admin:support:remove_admin")],
        [InlineKeyboardButton(text="💬 تنظیم پیام‌ها", callback_data="admin:support:message")],
        [InlineKeyboardButton(text="☎️ تنظیم آیدی پشتیبانی", callback_data="admin:support:username")],
        [InlineKeyboardButton(text="📩 تیکت‌های کاربران", callback_data="admin:support:tickets")],
        [InlineKeyboardButton(text="🔙 بازگشت", callback_data="admin:home")],
    ])
