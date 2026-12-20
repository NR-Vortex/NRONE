from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

def panel_admin_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➕ افزودن پنل جدید", callback_data="panel_add")],
        [InlineKeyboardButton(text="📋 لیست پنل‌ها", callback_data="panel_list")],
        [InlineKeyboardButton(text="🎯 اتصال پنل به محصولات", callback_data="panel_assign")],
        [InlineKeyboardButton(text="🔄 بررسی اتصال پنل‌ها", callback_data="panel_check_all")],
        [InlineKeyboardButton(text="🏠 بازگشت به مدیریت", callback_data="admin:home")],
    ])

def panel_back_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🔙 بازگشت", callback_data="panel_admin")]])

def panel_inbounds_keyboard(panel_id, inbounds):
    rows = []
    for inbound in inbounds:
        inbound_id = inbound.get("id")
        remark = inbound.get("remark") or f"Inbound {inbound_id}"
        rows.append([InlineKeyboardButton(text=f"📡 {remark}", callback_data=f"panel_inbound:{panel_id}:{inbound_id}")])
    rows.append([InlineKeyboardButton(text="🔙 بازگشت", callback_data="panel_list")])
    return InlineKeyboardMarkup(inline_keyboard=rows)

def inbound_actions_keyboard(panel_id):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➕ ساخت اینباند", callback_data=f"panel_inbound_create:{panel_id}")],
        [InlineKeyboardButton(text="🔄 بروزرسانی فهرست", callback_data=f"panel_inbounds:{panel_id}")],
        [InlineKeyboardButton(text="🔙 بازگشت", callback_data="panel_list")],
    ])

def panel_categories_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💎 آی‌پی ثابت", callback_data="panel_category_static")],
        [InlineKeyboardButton(text="🌍 مولتی لوکیشن", callback_data="panel_category_multi")],
        [InlineKeyboardButton(text="📨 پروکسی تلگرام", callback_data="panel_category_proxy")],
        [InlineKeyboardButton(text="🔙 بازگشت", callback_data="panel_admin")],
    ])
