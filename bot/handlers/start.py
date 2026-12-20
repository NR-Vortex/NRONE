
from html import escape

from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.types import Message
from aiogram.filters import CommandObject
from sqlalchemy import select

from backend.config import settings
from backend.database import AsyncSessionLocal
from backend.models.user import User
from backend.models.referral import Referral
from bot.keyboards.main import main_keyboard
from bot.services.force_join import check_user_membership, force_join_keyboard


router = Router()


@router.message(CommandStart())
async def start_handler(message: Message, command: CommandObject):
    telegram_user = message.from_user

    if telegram_user is None:
        return

    async with AsyncSessionLocal() as session:
        existing_user = await session.scalar(
            select(User).where(User.telegram_id == telegram_user.id)
        )
        if existing_user is not None and not existing_user.is_active:
            await message.answer("⛔ شما برای استفاده از ربات مسدود شده‌اید.")
            return

    if telegram_user.id not in settings.admin_ids_list:
        not_joined = await check_user_membership(message.bot, telegram_user.id)
        if not_joined:
            await message.answer("🔐 <b>عضویت در کانال‌های NRONE الزامی است</b>\n\nابتدا در کانال‌ها و گروه‌های زیر عضو شوید و سپس بررسی عضویت را بزنید.", reply_markup=force_join_keyboard(not_joined))
            return

    is_admin = telegram_user.id in settings.admin_ids_list

    user_name = escape(telegram_user.full_name)

    async with AsyncSessionLocal() as session:
        user = await session.scalar(
            select(User).where(
                User.telegram_id == telegram_user.id
            )
        )

        is_new_user = user is None
        if is_new_user:
            user = User(
                telegram_id=telegram_user.id,
                username=telegram_user.username,
                full_name=telegram_user.full_name,
                is_admin=is_admin,
            )
            session.add(user)
            await session.flush()

        else:
            user.username = telegram_user.username
            user.full_name = telegram_user.full_name
            user.is_admin = is_admin

        if command.args and command.args.startswith("ref_"):
            try:
                inviter_telegram_id = int(command.args[4:])
            except ValueError:
                inviter_telegram_id = None

            if inviter_telegram_id and inviter_telegram_id != telegram_user.id:
                inviter = await session.scalar(
                    select(User).where(User.telegram_id == inviter_telegram_id)
                )
                existing = await session.scalar(
                    select(Referral).where(Referral.invited_id == user.id)
                )
                if inviter and existing is None:
                    session.add(Referral(inviter_id=inviter.id, invited_id=user.id))

        await session.commit()

    welcome = (
        f"💗 کاربر عزیز <b>{user_name}</b> خوش آمدید 👨🏻‍🚀\n\n"
        "💎 بهترین سرور ها با اتصالی هوشمند مخصوص سخت‌ترین اختلال و قطعی ها\n"
        "مخصوص گیم و وب و کار های حساس همراه با آیپی ثابت ⚡"
    )

    await message.answer(
        welcome,
        reply_markup=main_keyboard(is_admin),
    )
