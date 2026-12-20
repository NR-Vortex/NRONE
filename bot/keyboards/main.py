
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton


def main_keyboard(is_admin: bool = False):
    buttons = [
        [
            InlineKeyboardButton(
                text="💎 خرید اشتراک اختصاصی VIP",
                callback_data="buy_vip"
            )
        ],
        [
            InlineKeyboardButton(
                text="🏃 سرویس های من",
                callback_data="my_services"
            ),
            InlineKeyboardButton(
                text="💡 آموزش استفاده",
                callback_data="tutorial"
            )
        ],
        [
            InlineKeyboardButton(
                text="☕ اعتبار من",
                callback_data="wallet"
            ),
            InlineKeyboardButton(
                text="🎁 جوایز",
                callback_data="lucky_dice"
            ),
            InlineKeyboardButton(
                text="🧑🏻 اکانت تست",
                callback_data="test_account"
            )
        ],
        [
            InlineKeyboardButton(
                text="📞 تماس با پشتیبانی",
                callback_data="support"
            ),
            InlineKeyboardButton(
                text="🎁 معرفی به دوستان",
                callback_data="referral"
            )
        ],
        [
            InlineKeyboardButton(
                text="✔️ خرید پنل همکاری NR TEAM",
                callback_data="reseller"
            )
        ]
    ]

    if is_admin:
        buttons.append([
            InlineKeyboardButton(
                text="⚙️ پنل مدیریت",
                callback_data="admin_panel"
            )
        ])

    return InlineKeyboardMarkup(inline_keyboard=buttons)


def subscription_keyboard(enabled_categories=None):
    enabled_categories = enabled_categories or {"static_ip", "multi_location", "telegram_proxy"}
    buttons = [
        *([[InlineKeyboardButton(
                text="💎 ویتوری اختصاصی آیپی ثابت",
                callback_data="static_ip"
            )]] if "static_ip" in enabled_categories else []),
        *([[InlineKeyboardButton(
                text="✔️ نامحدود تانل مولتی لوکیشن",
                callback_data="multi_location"
            )]] if "multi_location" in enabled_categories else []),
        *([[InlineKeyboardButton(
                text="📨 پروکسی اختصاصی تلگرام",
                callback_data="telegram_proxy"
            )]] if "telegram_proxy" in enabled_categories else []),
        [
            InlineKeyboardButton(
                text="🏠 بازگشت به منوی اصلی",
                callback_data="back_main"
            )
        ]
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)
def test_account_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🌐 تست آی‌پی ثابت", callback_data="test_static")],
        [InlineKeyboardButton(text="💎 تست مولتی لوکیشن", callback_data="test_multi")],
        [InlineKeyboardButton(text="🏠 بازگشت به منوی اصلی", callback_data="back_main")],
    ])


def dice_game_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎲 شروع بازی", callback_data="play_dice")],
        [InlineKeyboardButton(text="🏠 بازگشت به منوی اصلی", callback_data="back_main")],
    ])
