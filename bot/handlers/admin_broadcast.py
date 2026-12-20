import asyncio
from aiogram import Router, F
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.exceptions import TelegramAPIError
from sqlalchemy import select
from backend.config import settings
from backend.database import AsyncSessionLocal
from backend.models import User
from bot.keyboards.admin_broadcast import broadcast_menu_keyboard, broadcast_confirm_keyboard

router = Router()
class BroadcastStates(StatesGroup):
    waiting_content = State(); waiting_forward = State(); waiting_confirmation = State()
def admin(uid): return uid in settings.admin_ids_list

@router.callback_query(F.data == "admin_broadcast")
async def broadcast_menu(callback: CallbackQuery, state: FSMContext):
    if not admin(callback.from_user.id): await callback.answer("دسترسی ندارید.", show_alert=True); return
    await state.clear(); await callback.message.edit_text("📢 مدیریت پیام همگانی\n\nروش ارسال را انتخاب کنید:", reply_markup=broadcast_menu_keyboard()); await callback.answer()

@router.callback_query(F.data == "broadcast_new")
async def broadcast_new(callback: CallbackQuery, state: FSMContext):
    if not admin(callback.from_user.id): return
    await state.set_state(BroadcastStates.waiting_content); await callback.message.edit_text("✍️ محتوای پیام را ارسال کنید؛ متن، عکس، ویدیو، فایل، موسیقی، استیکر یا گیف."); await callback.answer()

@router.message(BroadcastStates.waiting_content)
async def receive_content(message: Message, state: FSMContext):
    if not admin(message.from_user.id): await state.clear(); return
    await state.update_data(source_chat_id=message.chat.id, source_message_id=message.message_id, mode="copy")
    await state.set_state(BroadcastStates.waiting_confirmation); await message.answer("👁 پیام دریافت شد. برای ارسال به همه تأیید می‌کنید؟", reply_markup=broadcast_confirm_keyboard())

@router.callback_query(F.data == "broadcast_forward")
async def broadcast_forward(callback: CallbackQuery, state: FSMContext):
    if not admin(callback.from_user.id): return
    await state.set_state(BroadcastStates.waiting_forward); await callback.message.edit_text("📨 پست کانال را مستقیماً برای ربات فوروارد کنید."); await callback.answer()

@router.message(BroadcastStates.waiting_forward)
async def receive_forward(message: Message, state: FSMContext):
    if not admin(message.from_user.id): await state.clear(); return
    if not message.forward_origin:
        await message.answer("❌ این پیام فورواردشده نیست."); return
    await state.update_data(source_chat_id=message.chat.id, source_message_id=message.message_id, mode="forward")
    await state.set_state(BroadcastStates.waiting_confirmation); await message.answer("📨 پست دریافت شد. برای ارسال به همه تأیید می‌کنید؟", reply_markup=broadcast_confirm_keyboard())

@router.callback_query(F.data == "broadcast_confirm", BroadcastStates.waiting_confirmation)
async def confirm_broadcast(callback: CallbackQuery, state: FSMContext):
    if not admin(callback.from_user.id): return
    data = await state.get_data(); await state.clear(); await callback.answer("ارسال شروع شد.")
    async with AsyncSessionLocal() as session:
        user_ids = (await session.scalars(select(User.telegram_id).where(User.is_active.is_(True)))).all()
    total = len(user_ids); success = 0; failed = 0
    await callback.message.edit_text("⏳ ارسال پیام همگانی در حال انجام است...")
    for user_id in user_ids:
        try:
            if data["mode"] == "forward": await callback.bot.forward_message(user_id, data["source_chat_id"], data["source_message_id"])
            else: await callback.bot.copy_message(user_id, data["source_chat_id"], data["source_message_id"])
            success += 1
        except (TelegramAPIError, Exception):
            failed += 1
        await asyncio.sleep(0.05)
    report = f"✅ ارسال تمام شد.\n\n👥 کل: {total}\n🟢 موفق: {success}\n🔴 ناموفق: {failed}"
    await callback.message.edit_text(report, reply_markup=broadcast_menu_keyboard())

@router.callback_query(F.data == "broadcast_cancel")
async def broadcast_cancel(callback: CallbackQuery, state: FSMContext):
    await state.clear(); await callback.message.edit_text("❌ ارسال لغو شد.", reply_markup=broadcast_menu_keyboard()); await callback.answer()
