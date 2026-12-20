from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

CATEGORIES = {"static_ip": "🇹🇷 آی‌پی ثابت", "multi_location": "🌍 مولتی لوکیشن", "telegram_proxy": "✈️ پروکسی تلگرام"}

def product_categories_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=CATEGORIES[c], callback_data=f"admin:products:category:{c}")] for c in CATEGORIES] + [[InlineKeyboardButton(text="🔙 بازگشت", callback_data="admin:home")]])

def category_management_keyboard(code, is_enabled):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➕ ساخت محصول جدید", callback_data=f"admin:product:add:{code}")],
        [InlineKeyboardButton(text="📋 محصولات ثبت‌شده", callback_data=f"admin:product:list:{code}")],
        [InlineKeyboardButton(text="🔴 خاموش کردن بخش" if is_enabled else "🟢 روشن کردن بخش", callback_data=f"admin:product:toggle:{code}")],
        [InlineKeyboardButton(text="🔙 بازگشت به دسته‌بندی", callback_data="admin:products")],
    ])

def product_list_keyboard(products, code):
    rows = [[InlineKeyboardButton(text=f"{'🟢' if p.is_active else '🔴'} {p.name}", callback_data=f"admin:product:view:{p.id}")] for p in products]
    rows.append([InlineKeyboardButton(text="🔙 بازگشت", callback_data=f"admin:products:category:{code}")])
    return InlineKeyboardMarkup(inline_keyboard=rows)
