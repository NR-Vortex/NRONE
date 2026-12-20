from aiogram import Bot, Router, F
from aiogram.types import (
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    CallbackQuery,
)
from sqlalchemy import select

from backend.database import AsyncSessionLocal
from backend.models import RequiredChannel
from backend.config import settings

router = Router()


async def get_required_channels():
    async with AsyncSessionLocal() as session:
        result = await session.scalars(
            select(RequiredChannel)
            .where(RequiredChannel.is_active.is_(True))
            .order_by(RequiredChannel.id)
        )
        return list(result.all())


async def check_user_membership(bot: Bot, user_id: int):
    not_joined = []

    for channel in await get_required_channels():
        try:
            member = await bot.get_chat_member(
                chat_id=channel.chat_id,
                user_id=user_id
            )

            if member.status not in (
                "creator",
                "administrator",
                "member"
            ):
                not_joined.append(channel)

        except Exception:
            not_joined.append(channel)

    return not_joined


def force_join_keyboard(channels):
    rows = []

    for channel in channels:
        rows.append([
            InlineKeyboardButton(
                text=f"📢 عضویت در {channel.title}",
                url=channel.invite_url
            )
        ])

    rows.append([
        InlineKeyboardButton(
            text="✅ بررسی عضویت",
            callback_data="check_force_join"
        )
    ])

    return InlineKeyboardMarkup(inline_keyboard=rows)


@router.callback_query(F.data == "check_force_join")
async def check_force_join_handler(callback: CallbackQuery):
    if callback.from_user.id not in settings.admin_ids_list:
        not_joined = await check_user_membership(
            callback.bot,
            callback.from_user.id
        )
    else:
        not_joined = []

    if not_joined:
        await callback.answer(
            "❌ هنوز در تمام کانال‌ها و گروه‌ها عضو نشده‌اید.",
            show_alert=True
        )

        try:
            await callback.message.edit_reply_markup(
                reply_markup=force_join_keyboard(not_joined)
            )
        except Exception:
            pass

        return

    await callback.answer("✅ عضویت شما تأیید شد.")

    from backend.database import AsyncSessionLocal
    from backend.models import User
    from sqlalchemy import select
    from bot.keyboards.main import main_keyboard

    telegram_user = callback.from_user
    is_admin = telegram_user.id in settings.admin_ids_list

    async with AsyncSessionLocal() as session:
        user = await session.scalar(
            select(User).where(
                User.telegram_id == telegram_user.id
            )
        )

        if user and not user.is_active:
            await callback.message.answer(
                "⛔ شما برای استفاده از ربات مسدود شده‌اید."
            )
            return

        if user is None:
            user = User(
                telegram_id=telegram_user.id,
                username=telegram_user.username,
                full_name=telegram_user.full_name,
                is_admin=is_admin
            )
            session.add(user)
        else:
            user.username = telegram_user.username
            user.full_name = telegram_user.full_name
            user.is_admin = is_admin

        await session.commit()

    await callback.message.delete()

    await callback.message.answer(
        "✅ عضویت شما تأیید شد.\n\n"
        "به ربات NRONE خوش آمدید.",
        reply_markup=main_keyboard(is_admin)
    )