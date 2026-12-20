from aiogram import Router, F
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton, Message
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from sqlalchemy import select
from backend.config import settings
from backend.database import AsyncSessionLocal
from backend.models.vpn_panel import VpnPanel
from bot.keyboards.panel_admin import panel_admin_keyboard, panel_back_keyboard, panel_categories_keyboard, panel_inbounds_keyboard, inbound_actions_keyboard
from backend.security import decrypt_password
from backend.services.xui_client import XUIClient, XUIConnectionError

router = Router()
class InboundStates(StatesGroup):
    remark = State()
    port = State()

def is_admin(user_id: int) -> bool:
    return user_id in settings.admin_ids_list

@router.callback_query(F.data == "panel_admin")
async def panel_admin_handler(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ دسترسی غیرمجاز", show_alert=True); return
    await callback.message.edit_text("🌐 <b>مدیریت پنل‌های VPN</b>\n\nلطفاً یکی از گزینه‌ها را انتخاب کنید:", reply_markup=panel_admin_keyboard())
    await callback.answer()

@router.callback_query(F.data == "panel_list")
async def panel_list_handler(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ دسترسی غیرمجاز", show_alert=True); return
    async with AsyncSessionLocal() as session:
        panels = (await session.scalars(select(VpnPanel).order_by(VpnPanel.id.desc()))).all()
    if not panels:
        await callback.message.edit_text("📭 هنوز هیچ پنلی ثبت نشده است.", reply_markup=panel_back_keyboard())
    else:
        text = "📋 <b>فهرست پنل‌های VPN</b>\n\n" + "\n".join(f"🆔 <code>{p.id}</code> | 📌 {p.name}\n🌐 {p.panel_url}\n📦 نسخه: {p.version or 'نامشخص'}\n🔌 {'🟢 متصل' if p.is_connected else '🔴 قطع'} | {'فعال' if p.is_enabled else 'غیرفعال'}\n━━━━━━━━━━━━━━" for p in panels)
        rows = []
        for p in panels:
            rows.append([InlineKeyboardButton(text=f"📡 اینباندهای {p.name}", callback_data=f"panel_inbounds:{p.id}")])
        rows.append([InlineKeyboardButton(text="🔙 بازگشت", callback_data="panel_admin")])
        keyboard = InlineKeyboardMarkup(inline_keyboard=rows)
        await callback.message.edit_text(text, reply_markup=keyboard)
    await callback.answer()

@router.callback_query(F.data.startswith("panel_inbounds:"))
async def panel_inbounds_handler(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ دسترسی غیرمجاز", show_alert=True); return
    panel_id = int(callback.data.split(":")[1])
    async with AsyncSessionLocal() as session:
        panel = await session.get(VpnPanel, panel_id)
    if panel is None:
        await callback.answer("پنل پیدا نشد.", show_alert=True); return
    client = None
    try:
        client = XUIClient(panel.panel_url, panel.username, decrypt_password(panel.password))
        await client.connect()
        inbounds = await client.get_inbounds()
        rows = [[InlineKeyboardButton(text=f"📡 {i.get('remark') or i.get('id')}", callback_data=f"panel_inbound:{panel.id}:{i.get('id')}")] for i in inbounds]
        rows.append([InlineKeyboardButton(text="➕ ساخت اینباند", callback_data=f"panel_inbound_create:{panel.id}")])
        rows.append([InlineKeyboardButton(text="🔙 بازگشت", callback_data="panel_list")])
        await callback.message.edit_text("📡 اینباندهای پنل را انتخاب کنید:", reply_markup=InlineKeyboardMarkup(inline_keyboard=rows))
        await callback.answer()
    except (XUIConnectionError, ValueError, RuntimeError) as exc:
        await callback.answer(str(exc), show_alert=True)
    finally:
        if client:
            await client.close()

@router.callback_query(F.data.startswith("panel_inbound_create:"))
async def inbound_create_start(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ دسترسی ندارید.", show_alert=True); return
    await state.clear(); await state.update_data(panel_id=int(callback.data.rsplit(":", 1)[1])); await state.set_state(InboundStates.remark)
    await callback.message.edit_text("➕ ساخت اینباند VLESS\n\nنام اینباند را وارد کنید:"); await callback.answer()

@router.message(InboundStates.remark)
async def inbound_remark(message: Message, state: FSMContext):
    remark=(message.text or '').strip()
    if not remark or len(remark)>100: await message.answer("❌ نام اینباند نامعتبر است."); return
    await state.update_data(remark=remark); await state.set_state(InboundStates.port); await message.answer("پورت اینباند را وارد کنید؛ مثلاً 443:")

@router.message(InboundStates.port)
async def inbound_port(message: Message, state: FSMContext):
    try: port=int((message.text or '').strip())
    except ValueError: await message.answer("❌ پورت باید عددی باشد."); return
    if not 1 <= port <= 65535: await message.answer("❌ پورت باید بین 1 و 65535 باشد."); return
    data=await state.get_data()
    async with AsyncSessionLocal() as session: panel=await session.get(VpnPanel,data['panel_id'])
    if panel is None: await state.clear(); await message.answer("❌ پنل پیدا نشد."); return
    client=None
    try:
        client=XUIClient(panel.panel_url,panel.username,decrypt_password(panel.password))
        await client.connect(); await client.create_vless_inbound(data['remark'],port)
        await state.clear(); await message.answer("✅ اینباند VLESS ساخته شد.",reply_markup=panel_back_keyboard())
    except (XUIConnectionError, ValueError, RuntimeError) as exc:
        await message.answer(f"❌ ساخت اینباند ناموفق بود: {exc}")
    finally:
        if client: await client.close()

@router.callback_query(F.data == "panel_add")
async def panel_add_handler(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ دسترسی غیرمجاز", show_alert=True); return
    await callback.message.edit_text("➕ <b>افزودن پنل جدید</b>\n\nفقط Sanaei 3x-ui نسخه 3.0.0 به بالا پذیرفته می‌شود.\n\nفرم ثبت پنل از بخش تنظیم پنل VPN انجام می‌شود.", reply_markup=panel_back_keyboard())
    await callback.answer()

@router.callback_query(F.data == "panel_assign")
async def panel_assign_handler(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ دسترسی غیرمجاز", show_alert=True); return
    await callback.message.edit_text("🎯 <b>انتخاب دسته محصولات</b>\n\nدسته موردنظر را انتخاب کنید:", reply_markup=panel_categories_keyboard())
    await callback.answer()

@router.callback_query(F.data == "panel_check_all")
async def panel_check_all_handler(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ دسترسی غیرمجاز", show_alert=True); return
    await callback.message.edit_text("🔄 بررسی اتصال نیازمند Endpoint واقعی API Sanaei است.\n\nفعلاً وضعیت پنل‌ها ساختگی تغییر نمی‌کند.", reply_markup=panel_back_keyboard())
    await callback.answer()

@router.callback_query(F.data.startswith("panel_category_"))
async def panel_category_handler(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ دسترسی غیرمجاز", show_alert=True); return
    labels = {"panel_category_static": "آی‌پی ثابت", "panel_category_multi": "مولتی لوکیشن", "panel_category_proxy": "پروکسی تلگرام"}
    await callback.message.edit_text(f"🎯 دسته انتخاب‌شده: <b>{labels.get(callback.data, 'نامعتبر')}</b>\n\nانتخاب پنل و فعال‌سازی دسته در مرحله بعد انجام می‌شود.", reply_markup=panel_back_keyboard())
    await callback.answer()
