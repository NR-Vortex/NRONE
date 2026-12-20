
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton


def admin_main_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="👥 مدیریت کاربران",
                    callback_data="admin:users"
                ),
                InlineKeyboardButton(
                    text="📦 محصولات",
                    callback_data="admin:products"
                ),
            ],
            [
                InlineKeyboardButton(
                    text="🎧 پشتیبانی",
                    callback_data="admin:support"
                ),
                InlineKeyboardButton(
                    text="💳 پرداخت",
                    callback_data="admin:payments"
                ),
            ],
            [
                InlineKeyboardButton(
                    text="📢 کانال‌ها",
                    callback_data="admin:channels"
                ),
                InlineKeyboardButton(
                    text="🖥 تنظیم پنل VPN",
                    callback_data="admin:vpn"
                ),
            ],
            [
                InlineKeyboardButton(
                    text="💰 بخش مالی",
                    callback_data="finance_admin"
                ),
                InlineKeyboardButton(
                    text="📣 پیام همگانی",
                    callback_data="admin_broadcast"
                ),
            ],
            [
                InlineKeyboardButton(
                    text="📊 گزارش",
                    callback_data="admin:reports"
                ),
            ],
            [
                InlineKeyboardButton(
                    text="⚙️ تنظیمات سیستم",
                    callback_data="admin:system"
                ),
                InlineKeyboardButton(
                    text="📚 راهنما",
                    callback_data="admin:help"
                ),
            ],
            [
                InlineKeyboardButton(
                    text="🔴 خاموش کردن ربات",
                    callback_data="admin:shutdown"
                ),
            ],
        ]
    )


def admin_back_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🔙 بازگشت به پنل مدیریت",
                    callback_data="admin:home"
                )
            ]
        ]
    )


def shutdown_confirm_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🔴 تأیید توقف ربات",
                    callback_data="admin:shutdown_confirm"
                )
            ],
            [
                InlineKeyboardButton(
                    text="❌ انصراف",
                    callback_data="admin:home"
                )
            ]
        ]
    )
