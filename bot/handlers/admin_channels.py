from aiogram import Router, F
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from aiogram.exceptions import TelegramBadRequest
from sqlalchemy import select

from backend.config import is_admin
from backend.database import AsyncSessionLocal
from backend.models import RequiredChannel

from bot.handlers.admin.menu import edit_admin_panel
from bot.keyboards.admin_channels import (
    channels_keyboard,
    channel_item_keyboard,
    channel_list_keyboard,
    channel_type_keyboard,
    channel_delete_keyboard,
)

router = Router()


class ChannelStates(StatesGroup):
    waiting_title = State()
    waiting_chat_id = State()
    waiting_invite = State()
    waiting_edit_value = State()


async def get_channel(channel_id):
    async with AsyncSessionLocal() as session:
        return await session.get(RequiredChannel, channel_id)


async def show_channel_list(callback):
    async with AsyncSessionLocal() as session:
        channels = list(
            (await session.scalars(
                select(RequiredChannel).order_by(RequiredChannel.id.desc())
            )).all()
        )

    if not channels:
        await edit_admin_panel(
            callback,
            "📋 هنوز هیچ کانالی ثبت نشده است.",
            channels_keyboard()
        )
        return

    lines = ["📋 فهرست کانال‌ها\n"]

    for channel in channels:
        status = "🟢 فعال" if channel.is_active else "🔴 غیرفعال"
        lines.append(
            f"{channel.id}. {channel.title} | {status}"
        )

    await edit_admin_panel(
        callback,
        "\n".join(lines),
        channel_list_keyboard(channels)
    )


@router.callback_query(F.data == "admin:channels")
async def channels_menu(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ دسترسی ندارید.", show_alert=True)
        return

    await state.clear()

    await edit_admin_panel(
        callback,
        "📢 مدیریت عضویت اجباری\n\n"
        "از گزینه‌های زیر استفاده کنید:",
        channels_keyboard()
    )


@router.callback_query(F.data == "channel_add")
async def channel_add(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ دسترسی ندارید.", show_alert=True)
        return

    await state.clear()
    await state.set_state(ChannelStates.waiting_title)

    await edit_admin_panel(
        callback,
        "➕ افزودن کانال یا گروه\n\n"
        "عنوان کانال یا گروه را ارسال کنید:"
    )


@router.message(ChannelStates.waiting_title)
async def channel_title(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        await state.clear()
        return

    title = (message.text or "").strip()

    if not title or len(title) > 200:
        await message.answer("❌ عنوان نامعتبر است. حداکثر ۲۰۰ کاراکتر وارد کنید.")
        return

    await state.update_data(title=title)
    await state.set_state(ChannelStates.waiting_chat_id)
    await message.answer(
        "🆔 Chat ID کانال یا گروه را ارسال کنید:\n\n"
        "مثال: -1001234567890"
    )


@router.message(ChannelStates.waiting_chat_id)
async def channel_chat_id(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        await state.clear()
        return

    chat_id = (message.text or "").strip()

    if not chat_id or len(chat_id) > 100:
        await message.answer("❌ Chat ID نامعتبر است.")
        return

    try:
        chat = await message.bot.get_chat(chat_id)
    except Exception:
        await message.answer(
            "❌ کانال یا گروه پیدا نشد.\n"
            "ربات باید به آن دسترسی داشته باشد."
        )
        return

    if chat.type not in ("channel", "group", "supergroup"):
        await message.answer("❌ نوع چت پشتیبانی نمی‌شود.")
        return

    await state.update_data(
        chat_id=str(chat_id),
        channel_type="channel" if chat.type == "channel" else "group"
    )
    await state.set_state(ChannelStates.waiting_invite)

    await message.answer(
        "🔗 لینک عضویت یا دعوت را ارسال کنید:\n"
        "مثال: https://t.me/your_channel"
    )


@router.message(ChannelStates.waiting_invite)
async def channel_invite(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        await state.clear()
        return

    invite_url = (message.text or "").strip()

    if not invite_url.startswith(("https://t.me/", "http://t.me/")):
        await message.answer("❌ لینک معتبر تلگرام ارسال کنید.")
        return

    data = await state.get_data()

    async with AsyncSessionLocal() as session:
        existing = await session.scalar(
            select(RequiredChannel).where(
                RequiredChannel.chat_id == data["chat_id"]
            )
        )

        if existing:
            await message.answer("❌ این کانال یا گروه قبلاً ثبت شده است.")
            return

        channel = RequiredChannel(
            title=data["title"],
            chat_id=data["chat_id"],
            channel_type=data["channel_type"],
            invite_url=invite_url,
            is_active=True,
        )

        session.add(channel)
        await session.commit()

    await state.clear()

    await message.answer(
        "✅ کانال یا گروه با موفقیت ثبت شد.\n\n"
        f"📌 عنوان: {data['title']}\n"
        f"🆔 شناسه: {data['chat_id']}"
    )


@router.callback_query(F.data == "channel_list")
async def channel_list(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ دسترسی ندارید.", show_alert=True)
        return

    await state.clear()
    await show_channel_list(callback)


@router.callback_query(F.data.startswith("channel_view:"))
async def channel_view(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ دسترسی ندارید.", show_alert=True)
        return

    channel_id = int(callback.data.split(":")[-1])
    channel = await get_channel(channel_id)

    if not channel:
        await callback.answer("کانال پیدا نشد.", show_alert=True)
        return

    status = "🟢 فعال" if channel.is_active else "🔴 غیرفعال"

    await edit_admin_panel(
        callback,
        "📢 مشخصات عضویت اجباری\n\n"
        f"🆔 شناسه: {channel.id}\n"
        f"📌 عنوان: {channel.title}\n"
        f"🔢 Chat ID: {channel.chat_id}\n"
        f"📂 نوع: {channel.channel_type}\n"
        f"🔗 لینک: {channel.invite_url}\n"
        f"📊 وضعیت: {status}",
        channel_item_keyboard(channel)
    )


@router.callback_query(F.data.startswith("channel_toggle:"))
async def channel_toggle(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ دسترسی ندارید.", show_alert=True)
        return

    channel_id = int(callback.data.split(":")[-1])

    async with AsyncSessionLocal() as session:
        channel = await session.get(RequiredChannel, channel_id)

        if not channel:
            await callback.answer("کانال پیدا نشد.", show_alert=True)
            return

        channel.is_active = not channel.is_active
        await session.commit()

    await callback.answer("وضعیت تغییر کرد.")
    await channel_view(
        callback.model_copy(update={
            "data": f"channel_view:{channel_id}"
        })
    )


@router.callback_query(F.data.startswith("channel_delete:"))
async def channel_delete(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ دسترسی ندارید.", show_alert=True)
        return

    channel_id = int(callback.data.split(":")[-1])

    channel = await get_channel(channel_id)

    if not channel:
        await callback.answer("کانال پیدا نشد.", show_alert=True)
        return

    await edit_admin_panel(
        callback,
        f"⚠️ حذف کانال یا گروه\n\n"
        f"آیا از حذف «{channel.title}» مطمئن هستید؟",
        channel_delete_keyboard(channel_id)
    )


@router.callback_query(F.data.startswith("channel_delete_confirm:"))
async def channel_delete_confirm(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ دسترسی ندارید.", show_alert=True)
        return

    channel_id = int(callback.data.split(":")[-1])

    async with AsyncSessionLocal() as session:
        channel = await session.get(RequiredChannel, channel_id)

        if channel:
            await session.delete(channel)
            await session.commit()

    await callback.answer("حذف انجام شد.")
    await show_channel_list(callback)