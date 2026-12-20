from aiogram import Router, F
from aiogram.types import CallbackQuery, Message, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from sqlalchemy import select
from backend.config import is_admin
from backend.database import AsyncSessionLocal
from backend.models import SupportSettings
from backend.models import SupportTicket, User
from bot.keyboards.admin_support import support_admin_keyboard

router = Router()

class SupportStates(StatesGroup):
    username = State()
    message = State()
    admin_id = State()
    reply = State()

async def settings_row(session):
    row = await session.scalar(select(SupportSettings).limit(1))
    if row is None:
        row = SupportSettings()
        session.add(row)
        await session.flush()
    return row

@router.callback_query(F.data == "admin:support")
async def support_menu(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ دسترسی ندارید.", show_alert=True); return
    await callback.message.edit_text("🎧 تنظیمات پشتیبانی", reply_markup=support_admin_keyboard())
    await callback.answer()

@router.callback_query(F.data == "admin:support:username")
async def support_username_start(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id): return
    await state.set_state(SupportStates.username)
    await callback.message.answer("آیدی پشتیبانی را بدون @ وارد کنید:")
    await callback.answer()

@router.message(SupportStates.username)
async def support_username_save(message: Message, state: FSMContext):
    username = (message.text or "").strip().lstrip("@")
    if not username or " " in username:
        await message.answer("❌ آیدی نامعتبر است."); return
    async with AsyncSessionLocal() as session:
        row = await settings_row(session); row.support_username = username; await session.commit()
    await state.clear(); await message.answer("✅ آیدی پشتیبانی ذخیره شد.", reply_markup=support_admin_keyboard())

@router.callback_query(F.data == "admin:support:message")
async def support_message_start(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id): return
    await state.set_state(SupportStates.message)
    await callback.message.answer("متن جدید پشتیبانی را ارسال کنید:")
    await callback.answer()

@router.message(SupportStates.message)
async def support_message_save(message: Message, state: FSMContext):
    async with AsyncSessionLocal() as session:
        row = await settings_row(session); row.support_text = message.text or ""; await session.commit()
    await state.clear(); await message.answer("✅ متن پشتیبانی ذخیره شد.", reply_markup=support_admin_keyboard())

@router.callback_query(F.data == "admin:support:add_admin")
async def support_admin_start(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ دسترسی ندارید.", show_alert=True); return
    await state.set_state(SupportStates.admin_id)
    await callback.message.answer("آیدی عددی ادمین جدید را ارسال کنید:")
    await callback.answer()

@router.callback_query(F.data == "admin:support:remove_admin")
async def remove_admin_list(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ دسترسی ندارید.", show_alert=True); return
    from backend.models import User
    async with AsyncSessionLocal() as session:
        admins = (await session.scalars(select(User).where(User.is_admin.is_(True)).order_by(User.id))).all()
    rows = []
    for user in admins:
        label = f"👤 {user.full_name or 'بدون نام'} | {user.username or user.telegram_id}"
        rows.append([InlineKeyboardButton(text=label[:64], callback_data=f"admin:support:remove:{user.telegram_id}")])
    rows.append([InlineKeyboardButton(text="🔙 بازگشت", callback_data="admin:support")])
    await callback.message.edit_text("➖ ادمینی را برای حذف دسترسی انتخاب کنید:", reply_markup=InlineKeyboardMarkup(inline_keyboard=rows))
    await callback.answer()

@router.callback_query(F.data.startswith("admin:support:remove:"))
async def remove_admin(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ دسترسی ندارید.", show_alert=True); return
    telegram_id = int(callback.data.rsplit(":", 1)[1])
    if telegram_id == callback.from_user.id:
        await callback.answer("❌ نمی‌توانید دسترسی خودتان را حذف کنید.", show_alert=True); return
    from backend.models import User
    async with AsyncSessionLocal() as session:
        user = await session.scalar(select(User).where(User.telegram_id == telegram_id))
        if user is None:
            await callback.answer("کاربر پیدا نشد.", show_alert=True); return
        user.is_admin = False
        await session.commit()
        name = user.full_name or str(telegram_id)
    await callback.answer("دسترسی ادمین حذف شد.", show_alert=True)
    await callback.message.edit_text(f"✅ دسترسی ادمین {name} حذف شد.", reply_markup=support_admin_keyboard())

@router.callback_query(F.data == "admin:support:tickets")
async def ticket_list(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ دسترسی ندارید.", show_alert=True); return
    async with AsyncSessionLocal() as session:
        tickets = (await session.scalars(select(SupportTicket).where(SupportTicket.status == "open").order_by(SupportTicket.id.desc()))).all()
    rows = [[InlineKeyboardButton(text=f"📩 تیکت #{ticket.id}", callback_data=f"admin:support:ticket:{ticket.id}")] for ticket in tickets]
    rows.append([InlineKeyboardButton(text="🔙 بازگشت", callback_data="admin:support")])
    await callback.message.edit_text("📩 تیکت‌های باز کاربران" if tickets else "تیکت بازی وجود ندارد.", reply_markup=InlineKeyboardMarkup(inline_keyboard=rows))
    await callback.answer()

@router.callback_query(F.data.startswith("admin:support:ticket:"))
async def ticket_view(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ دسترسی ندارید.", show_alert=True); return
    ticket_id = int(callback.data.rsplit(":", 1)[1])
    async with AsyncSessionLocal() as session:
        ticket = await session.get(SupportTicket, ticket_id)
        user = await session.get(User, ticket.user_id) if ticket else None
    if not ticket or not user:
        await callback.answer("تیکت پیدا نشد.", show_alert=True); return
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="✍️ پاسخ", callback_data=f"admin:support:reply:{ticket.id}")], [InlineKeyboardButton(text="✅ بستن تیکت", callback_data=f"admin:support:close:{ticket.id}")], [InlineKeyboardButton(text="🔙 فهرست", callback_data="admin:support:tickets")]])
    await callback.message.edit_text(f"📩 تیکت #{ticket.id}\n👤 {user.full_name or '-'}\n🆔 {user.telegram_id}\n\n{ticket.message}", reply_markup=kb)
    await callback.answer()

@router.callback_query(F.data.startswith("admin:support:reply:"))
async def ticket_reply_start(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id): return
    await state.update_data(ticket_id=int(callback.data.rsplit(":", 1)[1])); await state.set_state(SupportStates.reply)
    await callback.message.answer("✍️ پاسخ خود را ارسال کنید:"); await callback.answer()

@router.message(SupportStates.reply)
async def ticket_reply(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id): await state.clear(); return
    data = await state.get_data()
    async with AsyncSessionLocal() as session:
        ticket = await session.get(SupportTicket, data["ticket_id"])
        user = await session.get(User, ticket.user_id) if ticket else None
    if not ticket or not user:
        await state.clear(); await message.answer("تیکت پیدا نشد."); return
    await message.bot.send_message(user.telegram_id, f"💬 پاسخ پشتیبانی به تیکت #{ticket.id}:\n\n{message.text}")
    await state.clear(); await message.answer("✅ پاسخ برای کاربر ارسال شد.", reply_markup=support_admin_keyboard())

@router.callback_query(F.data.startswith("admin:support:close:"))
async def ticket_close(callback: CallbackQuery):
    if not is_admin(callback.from_user.id): return
    ticket_id = int(callback.data.rsplit(":", 1)[1])
    async with AsyncSessionLocal() as session:
        ticket = await session.get(SupportTicket, ticket_id)
        if ticket:
            ticket.status = "closed"; await session.commit()
            user = await session.get(User, ticket.user_id)
        else: user = None
    if user: await callback.bot.send_message(user.telegram_id, f"✅ تیکت #{ticket_id} توسط پشتیبانی بسته شد.")
    await callback.answer("تیکت بسته شد."); await callback.message.edit_text("✅ تیکت بسته شد.", reply_markup=support_admin_keyboard())

@router.message(SupportStates.admin_id)
async def support_admin_save(message: Message, state: FSMContext):
    try:
        telegram_id = int((message.text or "").strip())
    except ValueError:
        await message.answer("❌ آیدی باید عددی باشد."); return
    from backend.models import User
    async with AsyncSessionLocal() as session:
        user = await session.scalar(select(User).where(User.telegram_id == telegram_id))
        if user is None:
            await message.answer("❌ این کاربر هنوز با ربات شروع نکرده است.")
            return
        user.is_admin = True
        await session.commit()
    await state.clear()
    await message.answer("✅ دسترسی ادمین فعال شد.", reply_markup=support_admin_keyboard())
