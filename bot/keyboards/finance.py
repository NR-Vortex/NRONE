from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

def finance_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💳 مدیریت روش‌های پرداخت", callback_data="payment_admin")],
        [InlineKeyboardButton(text="➕ افزایش موجودی کاربران", callback_data="finance_add_balance")],
        [InlineKeyboardButton(text="📥 درخواست‌های واریز", callback_data="finance_deposits")],
        [InlineKeyboardButton(text="📊 گزارش تراکنش‌ها", callback_data="finance_transactions")],
        [InlineKeyboardButton(text="🎁 مدیریت کدهای هدیه", callback_data="finance_gifts")],
        [InlineKeyboardButton(text="⚙️ تنظیمات مالی", callback_data="finance_settings")],
        [InlineKeyboardButton(text="🔙 بازگشت به مدیریت", callback_data="admin:home")],
    ])

def payment_admin_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➕ افزودن روش پرداخت", callback_data="payment_add")],
        [InlineKeyboardButton(text="📋 فهرست روش‌های پرداخت", callback_data="payment_list")],
        [InlineKeyboardButton(text="✏️ ویرایش روش پرداخت", callback_data="payment_edit_list")],
        [InlineKeyboardButton(text="🔄 فعال / غیرفعال کردن", callback_data="payment_toggle_list")],
        [InlineKeyboardButton(text="🗑 حذف روش پرداخت", callback_data="payment_delete_list")],
        [InlineKeyboardButton(text="🔙 بازگشت به امور مالی", callback_data="finance_admin")],
    ])
