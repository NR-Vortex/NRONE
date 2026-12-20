from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton


def reports_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text="➕ افزودن / تعویض گروه گزارش‌ها",
                callback_data="report_group_connect"
            )
        ],
        [
            InlineKeyboardButton(text="📋 مشاهده تاپیک‌ها", callback_data="report_topics")
        ],
        [
            InlineKeyboardButton(
                text="🔍 بررسی اتصال گروه",
                callback_data="report_check"
            )
        ],
        [InlineKeyboardButton(text="🗑 قطع اتصال گروه", callback_data="report_group_disconnect")],
        [
            InlineKeyboardButton(
                text="🔙 بازگشت به پنل مدیریت",
                callback_data="admin:home"
            )
        ]
    ])
