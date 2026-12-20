from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton


def channels_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text="➕ افزودن کانال یا گروه",
                callback_data="channel_add"
            )
        ],
        [
            InlineKeyboardButton(
                text="📋 فهرست کانال‌ها",
                callback_data="channel_list"
            )
        ],
        [
            InlineKeyboardButton(
                text="🔙 بازگشت به پنل مدیریت",
                callback_data="admin:home"
            )
        ]
    ])


def channel_item_keyboard(channel):
    status = "🟢 فعال" if channel.is_active else "🔴 غیرفعال"

    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text=f"{status} | تغییر وضعیت",
                callback_data=f"channel_toggle:{channel.id}"
            )
        ],
        [
            InlineKeyboardButton(
                text="✏️ ویرایش",
                callback_data=f"channel_edit:{channel.id}"
            ),
            InlineKeyboardButton(
                text="🗑 حذف",
                callback_data=f"channel_delete:{channel.id}"
            )
        ],
        [
            InlineKeyboardButton(
                text="🔙 فهرست کانال‌ها",
                callback_data="channel_list"
            )
        ]
    ])


def channel_list_keyboard(channels):
    rows = []

    for channel in channels:
        status = "🟢" if channel.is_active else "🔴"
        rows.append([
            InlineKeyboardButton(
                text=f"{status} {channel.title}",
                callback_data=f"channel_view:{channel.id}"
            )
        ])

    rows.extend([
        [
            InlineKeyboardButton(
                text="➕ افزودن کانال",
                callback_data="channel_add"
            )
        ],
        [
            InlineKeyboardButton(
                text="🔙 بازگشت",
                callback_data="admin:channels"
            )
        ]
    ])

    return InlineKeyboardMarkup(inline_keyboard=rows)


def channel_type_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text="📢 کانال",
                callback_data="channel_type:channel"
            ),
            InlineKeyboardButton(
                text="👥 گروه",
                callback_data="channel_type:group"
            )
        ],
        [
            InlineKeyboardButton(
                text="❌ انصراف",
                callback_data="admin:channels"
            )
        ]
    ])


def channel_delete_keyboard(channel_id):
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text="🗑 بله، حذف شود",
                callback_data=f"channel_delete_confirm:{channel_id}"
            )
        ],
        [
            InlineKeyboardButton(
                text="❌ انصراف",
                callback_data=f"channel_view:{channel_id}"
            )
        ]
    ])