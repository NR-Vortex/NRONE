
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton


def users_menu_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text="🔎 جستجوی کاربر",
                callback_data="admin:user_search"
            )
        ],
        [
            InlineKeyboardButton(
                text="📊 آمار کاربران",
                callback_data="admin:user_stats"
            )
        ],
        [
            InlineKeyboardButton(
                text="🔙 بازگشت",
                callback_data="admin:home"
            )
        ]
    ])


def user_result_keyboard(user):
    name = user.full_name or user.username or str(user.telegram_id)

    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text=f"👤 {name[:25]} | {user.telegram_id}",
                callback_data=f"admin:user:{user.telegram_id}"
            )
        ],
        [
            InlineKeyboardButton(
                text="🔎 جستجوی مجدد",
                callback_data="admin:user_search"
            ),
            InlineKeyboardButton(
                text="🔙 بازگشت",
                callback_data="admin:users"
            )
        ]
    ])


def user_profile_keyboard(user):
    status_text = "🔓 آزاد کردن کاربر" if not user.is_active else "🔒 مسدود کردن کاربر"

    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text="💰 شارژ دستی حساب",
                callback_data=f"admin:user_charge:{user.telegram_id}"
            )
        ],
        [
            InlineKeyboardButton(
                text="➖ کسر دستی موجودی",
                callback_data=f"admin:user_deduct:{user.telegram_id}"
            )
        ],
        [
            InlineKeyboardButton(
                text=status_text,
                callback_data=f"admin:user_block:{user.telegram_id}"
            )
        ],
        [
            InlineKeyboardButton(
                text="📦 محصولات خریداری‌شده",
                callback_data=f"admin:user_products:{user.telegram_id}"
            )
        ],
        [
            InlineKeyboardButton(
                text="🔙 بازگشت به کاربران",
                callback_data="admin:users"
            )
        ]
    ])


def user_stats_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text="📅 آمار امروز",
                callback_data="admin:stats:day"
            )
        ],
        [
            InlineKeyboardButton(
                text="📆 آمار هفته",
                callback_data="admin:stats:week"
            )
        ],
        [
            InlineKeyboardButton(
                text="🗓 آمار ماه",
                callback_data="admin:stats:month"
            )
        ],
        [
            InlineKeyboardButton(
                text="📊 آمار کلی",
                callback_data="admin:stats:all"
            )
        ],
        [
            InlineKeyboardButton(
                text="🔙 بازگشت",
                callback_data="admin:users"
            )
        ]
    ])


def back_to_profile_keyboard(telegram_id):
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text="🔙 بازگشت به پرونده کاربر",
                callback_data=f"admin:user:{telegram_id}"
            )
        ]
    ])
