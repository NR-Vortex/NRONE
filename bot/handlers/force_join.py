from aiogram import Router, F
from aiogram.types import CallbackQuery
from bot.services.force_join import check_user_membership, force_join_keyboard
from bot.keyboards.main import main_keyboard
from backend.config import settings

router = Router()

@router.callback_query(F.data == "check_force_join")
async def check_force_join_handler(callback: CallbackQuery):
    not_joined = await check_user_membership(callback.bot, callback.from_user.id)
    if not_joined:
        await callback.answer("❌ هنوز در تمام کانال‌ها عضو نشده‌اید.", show_alert=True)
        await callback.message.edit_reply_markup(reply_markup=force_join_keyboard(not_joined))
        return
    await callback.answer("✅ عضویت شما تأیید شد.")
    await callback.message.edit_text("✅ عضویت تأیید شد. به منوی اصلی خوش آمدید.")
    await callback.bot.send_message(callback.from_user.id, "🏠 منوی اصلی", reply_markup=main_keyboard(callback.from_user.id in settings.admin_ids_list))
