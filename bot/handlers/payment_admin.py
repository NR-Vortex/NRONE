from aiogram import Router, F
from aiogram.types import CallbackQuery, Message, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from sqlalchemy import select
from backend.config import settings
from backend.database import AsyncSessionLocal
from backend.models import PaymentMethod

router = Router()
class PaymentStates(StatesGroup):
    title = State(); description = State(); info = State()
    edit_title = State(); edit_description = State(); edit_info = State()

def admin(uid): return uid in settings.admin_ids_list
def menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➕ افزودن روش پرداخت", callback_data="payment_add")],
        [InlineKeyboardButton(text="📋 فهرست روش‌ها", callback_data="payment_list")],
        [InlineKeyboardButton(text="🔙 بازگشت", callback_data="finance_admin")],
    ])

def types_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⭐ تلگرام استارز", callback_data="paytype:stars")],
        [InlineKeyboardButton(text="₿ ارز دیجیتال", callback_data="paytype:crypto")],
        [InlineKeyboardButton(text="💳 کارت به کارت", callback_data="paytype:card")],
        [InlineKeyboardButton(text="🌐 درگاه پرداخت", callback_data="paytype:gateway")],
        [InlineKeyboardButton(text="🔙 بازگشت", callback_data="payment_admin")],
    ])

@router.callback_query(F.data == "payment_admin")
async def payment_admin(callback: CallbackQuery, state: FSMContext):
    if not admin(callback.from_user.id): await callback.answer("⛔ دسترسی ندارید.", show_alert=True); return
    await state.clear(); await callback.message.edit_text("💳 مدیریت روش‌های پرداخت", reply_markup=menu()); await callback.answer()

@router.callback_query(F.data == "payment_add")
async def add_start(callback: CallbackQuery, state: FSMContext):
    if not admin(callback.from_user.id): return
    await state.clear(); await callback.message.edit_text("نوع روش پرداخت را انتخاب کنید:", reply_markup=types_menu()); await callback.answer()

@router.callback_query(F.data.startswith("paytype:"))
async def payment_type(callback: CallbackQuery, state: FSMContext):
    method_type = callback.data.split(":", 1)[1]
    if method_type not in {"stars", "crypto", "card", "gateway"}:
        await callback.answer("نوع نامعتبر است.", show_alert=True); return
    await state.update_data(method_type=method_type); await state.set_state(PaymentStates.title)
    await callback.message.edit_text("عنوان نمایشی روش پرداخت را وارد کنید:"); await callback.answer()

@router.message(PaymentStates.title)
async def add_title(message: Message, state: FSMContext):
    value = (message.text or "").strip()
    if not value or len(value) > 100: await message.answer("❌ عنوان نامعتبر است."); return
    await state.update_data(title=value); await state.set_state(PaymentStates.description); await message.answer("توضیحات را وارد کنید یا - بفرستید:")

@router.message(PaymentStates.description)
async def add_description(message: Message, state: FSMContext):
    value = (message.text or "").strip(); await state.update_data(description="" if value == "-" else value); await state.set_state(PaymentStates.info); await message.answer("اطلاعات پرداخت را وارد کنید:")

@router.message(PaymentStates.info)
async def add_info(message: Message, state: FSMContext):
    value = (message.text or "").strip()
    if not value: await message.answer("❌ اطلاعات پرداخت نمی‌تواند خالی باشد."); return
    data = await state.get_data()
    async with AsyncSessionLocal() as session:
        import json
        session.add(PaymentMethod(title=data["title"], method_type=data.get("method_type", "manual"), description=data["description"], payment_info=value, config=json.dumps({"value": value}, ensure_ascii=False), is_active=True, sort_order=0)); await session.commit()
    await state.clear(); await message.answer("✅ روش پرداخت ثبت شد.", reply_markup=menu())

@router.callback_query(F.data == "payment_list")
async def payment_list(callback: CallbackQuery):
    if not admin(callback.from_user.id): await callback.answer("⛔ دسترسی ندارید.", show_alert=True); return
    async with AsyncSessionLocal() as session: methods = (await session.scalars(select(PaymentMethod).order_by(PaymentMethod.sort_order, PaymentMethod.id))).all()
    rows = [[InlineKeyboardButton(text=f"{'🟢' if m.is_active else '🔴'} {m.title}", callback_data=f"payment_view:{m.id}")] for m in methods]
    rows.append([InlineKeyboardButton(text="🔙 بازگشت", callback_data="payment_admin")])
    await callback.message.edit_text("📋 فهرست روش‌های پرداخت" if methods else "روشی ثبت نشده است.", reply_markup=InlineKeyboardMarkup(inline_keyboard=rows)); await callback.answer()

@router.callback_query(F.data.startswith("payment_view:"))
async def payment_view(callback: CallbackQuery):
    mid = int(callback.data.split(":")[1])
    async with AsyncSessionLocal() as session: m = await session.get(PaymentMethod, mid)
    if not m: await callback.answer("روش پیدا نشد.", show_alert=True); return
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="✏️ ویرایش", callback_data=f"payment_edit:{mid}")], [InlineKeyboardButton(text="🔴 غیرفعال کردن" if m.is_active else "🟢 فعال کردن", callback_data=f"payment_toggle:{mid}")], [InlineKeyboardButton(text="🗑 حذف", callback_data=f"payment_delete:{mid}")], [InlineKeyboardButton(text="🔙 بازگشت", callback_data="payment_list")]])
    await callback.message.edit_text(f"💳 <b>{m.title}</b>\n\n{m.description or ''}\n\n📌 {m.payment_info}\nوضعیت: {'فعال' if m.is_active else 'غیرفعال'}", reply_markup=kb); await callback.answer()

@router.callback_query(F.data.startswith("payment_edit:"))
async def payment_edit_start(callback: CallbackQuery, state: FSMContext):
    if not admin(callback.from_user.id):
        await callback.answer("⛔ دسترسی ندارید.", show_alert=True); return
    mid = int(callback.data.split(":")[1])
    async with AsyncSessionLocal() as session:
        m = await session.get(PaymentMethod, mid)
    if not m:
        await callback.answer("روش پیدا نشد.", show_alert=True); return
    await state.update_data(method_id=mid, title=m.title, description=m.description or "", info=m.payment_info)
    await state.set_state(PaymentStates.edit_title)
    await callback.message.edit_text("✏️ عنوان جدید را وارد کنید؛ برای حفظ عنوان فعلی `-` بفرستید:")
    await callback.answer()

@router.message(PaymentStates.edit_title)
async def payment_edit_title(message: Message, state: FSMContext):
    value = (message.text or "").strip(); data = await state.get_data()
    value = data["title"] if value == "-" else value
    if not value or len(value) > 100:
        await message.answer("❌ عنوان نامعتبر است."); return
    await state.update_data(title=value); await state.set_state(PaymentStates.edit_description)
    await message.answer("توضیحات جدید را وارد کنید؛ `-` برای حفظ مقدار فعلی و `/skip` برای حذف:")

@router.message(PaymentStates.edit_description)
async def payment_edit_description(message: Message, state: FSMContext):
    value = (message.text or "").strip(); data = await state.get_data()
    if value == "-": value = data["description"]
    elif value == "/skip": value = ""
    if len(value) > 4000:
        await message.answer("❌ توضیحات بیش از حد طولانی است."); return
    await state.update_data(description=value); await state.set_state(PaymentStates.edit_info)
    await message.answer("اطلاعات پرداخت جدید را وارد کنید؛ `-` برای حفظ مقدار فعلی:")

@router.message(PaymentStates.edit_info)
async def payment_edit_info(message: Message, state: FSMContext):
    value = (message.text or "").strip(); data = await state.get_data()
    value = data["info"] if value == "-" else value
    if not value:
        await message.answer("❌ اطلاعات پرداخت نمی‌تواند خالی باشد."); return
    async with AsyncSessionLocal() as session:
        m = await session.get(PaymentMethod, data["method_id"])
        if not m:
            await state.clear(); await message.answer("❌ روش پیدا نشد."); return
        m.title = data["title"]; m.description = data["description"]; m.payment_info = value
        await session.commit()
    await state.clear(); await message.answer("✅ روش پرداخت ویرایش شد.", reply_markup=menu())

@router.callback_query(F.data.startswith("payment_toggle:"))
async def payment_toggle(callback: CallbackQuery):
    mid = int(callback.data.split(":")[1])
    async with AsyncSessionLocal() as session:
        m = await session.get(PaymentMethod, mid)
        if not m: await callback.answer("روش پیدا نشد.", show_alert=True); return
        m.is_active = not m.is_active; await session.commit()
    await callback.answer("وضعیت تغییر کرد."); await payment_view(callback)

@router.callback_query(F.data.startswith("payment_delete:"))
async def payment_delete(callback: CallbackQuery):
    mid = int(callback.data.split(":")[1])
    async with AsyncSessionLocal() as session:
        m = await session.get(PaymentMethod, mid)
        if m: await session.delete(m); await session.commit()
    await callback.answer("حذف شد."); await callback.message.edit_text("روش پرداخت حذف شد.", reply_markup=menu())
