from aiogram import Router, F
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.exceptions import TelegramBadRequest
from sqlalchemy import select

from backend.database import AsyncSessionLocal
from backend.models import ReportGroup, ReportTopic
from backend.config import is_admin

from bot.handlers.admin.menu import edit_admin_panel
from bot.keyboards.admin_reports import reports_keyboard

router = Router()

TOPICS = [
    ("users", "کاربران و عضویت‌ها"),
    ("purchases", "خرید سرویس‌ها"),
    ("payments", "پرداخت‌ها"),
    ("renewals", "تمدید سرویس‌ها"),
    ("panels", "پنل‌ها و سرورها"),
    ("wallet", "کیف پول و تراکنش‌ها"),
    ("errors", "خطاهای ربات"),
    ("admins", "فعالیت‌های مدیران"),
]


class ReportStates(StatesGroup):
    group_id = State()


@router.callback_query(F.data == "admin:reports")
async def reports_menu(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ دسترسی ندارید.", show_alert=True)
        return

    await state.clear()

    async with AsyncSessionLocal() as session:
        group = await session.scalar(
            select(ReportGroup)
            .where(ReportGroup.is_active.is_(True))
            .order_by(ReportGroup.id.desc())
        )

        if group:
            topics = list(
                (await session.scalars(
                    select(ReportTopic)
                    .where(ReportTopic.group_id == group.id)
                    .order_by(ReportTopic.id)
                )).all()
            )
            text = (
                "📊 تنظیم گروه گزارش‌های ربات\n\n"
                "🟢 گروه گزارش‌ها متصل است.\n"
                f"🆔 Chat ID: {group.chat_id}\n"
                f"📌 تعداد تاپیک‌های ثبت‌شده: {len(topics)}"
            )
        else:
            text = (
                "📊 تنظیم گروه گزارش‌های ربات\n\n"
                "🔴 هنوز گروهی متصل نشده است.\n\n"
                "برای اتصال، گروه را به سوپرگروه تبدیل کنید، "
                "Topics را فعال کنید و ربات را ادمین قرار دهید."
            )

    await edit_admin_panel(
        callback,
        text,
        reports_keyboard()
    )


@router.callback_query(F.data == "report_group_connect")
async def report_group_connect(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ دسترسی ندارید.", show_alert=True)
        return

    await state.clear()
    await state.set_state(ReportStates.group_id)

    await edit_admin_panel(
        callback,
        "🔗 اتصال گروه گزارش‌ها\n\n"
        "Chat ID سوپرگروه را ارسال کنید.\n\n"
        "مثال:\n"
        "-1001234567890\n\n"
        "شرایط:\n"
        "۱. گروه باید سوپرگروه باشد.\n"
        "۲. قابلیت Topics فعال باشد.\n"
        "۳. ربات باید ادمین گروه باشد."
    )


@router.message(ReportStates.group_id)
async def report_group_id(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        await state.clear()
        return

    raw_id = (message.text or "").strip()

    try:
        chat_id = int(raw_id)
    except ValueError:
        await message.answer("❌ Chat ID باید عددی باشد.")
        return

    try:
        chat = await message.bot.get_chat(chat_id)

        if chat.type != "supergroup":
            await message.answer("❌ گروه باید سوپرگروه باشد.")
            return

        if not chat.is_forum:
            await message.answer(
                "❌ قابلیت Topics در این گروه فعال نیست.\n"
                "ابتدا از تنظیمات تلگرام آن را فعال کنید."
            )
            return

        bot_member = await message.bot.get_chat_member(
            chat_id=chat_id,
            user_id=message.bot.id
        )

        if bot_member.status not in ("administrator", "creator"):
            await message.answer("❌ ربات باید ادمین گروه باشد.")
            return

        if not getattr(bot_member, "can_manage_topics", False):
            await message.answer(
                "❌ ربات دسترسی مدیریت تاپیک‌ها ندارد.\n"
                "دسترسی Manage Topics را برای ربات فعال کنید."
            )
            return

    except Exception:
        await message.answer(
            "❌ بررسی گروه ناموفق بود.\n"
            "Chat ID و دسترسی‌های ربات را بررسی کنید."
        )
        return

    created_topics = []

    try:
        for key, title in TOPICS:
            topic = await message.bot.create_forum_topic(
                chat_id=chat_id,
                name=title
            )
            created_topics.append({
                "key": key,
                "title": title,
                "thread_id": topic.message_thread_id
            })

        async with AsyncSessionLocal() as session:
            old_groups = list(
                (await session.scalars(
                    select(ReportGroup).where(
                        ReportGroup.is_active.is_(True)
                    )
                )).all()
            )

            for old_group in old_groups:
                old_group.is_active = False

            group = await session.scalar(
                select(ReportGroup).where(ReportGroup.chat_id == chat_id)
            )
            if group is None:
                group = ReportGroup(
                    chat_id=chat_id,
                    title=chat.title or "گروه گزارش‌ها",
                    is_active=True
                )
                session.add(group)
                await session.flush()
            else:
                group.title = chat.title or group.title
                group.is_active = True
                old_topics = list((await session.scalars(
                    select(ReportTopic).where(ReportTopic.group_id == group.id)
                )).all())
                for old_topic in old_topics:
                    await session.delete(old_topic)
                await session.flush()

            for topic in created_topics:
                session.add(
                    ReportTopic(
                        group_id=group.id,
                        topic_key=topic["key"],
                        topic_name=topic["title"],
                        message_thread_id=topic["thread_id"]
                    )
                )

            await session.commit()

    except Exception as error:
        # حذف تاپیک‌هایی که قبل از بروز خطا ساخته شده‌اند
        for topic in created_topics:
            try:
                await message.bot.delete_forum_topic(
                    chat_id=chat_id,
                    message_thread_id=topic["thread_id"]
                )
            except Exception:
                pass

        await message.answer(
            "❌ اتصال گروه یا ساخت تاپیک‌ها ناموفق بود.\n"
            "دسترسی‌های ربات و وضعیت دیتابیس را بررسی کنید."
        )
        await state.clear()
        return

    await state.clear()

    await message.answer(
        "✅ گروه گزارش‌ها با موفقیت متصل شد.\n\n"
        f"📌 نام گروه: {chat.title}\n"
        f"🆔 شناسه گروه: {chat_id}\n"
        f"📂 تعداد تاپیک ساخته‌شده: {len(created_topics)}\n\n"
        "تاپیک‌های گزارش آماده استفاده هستند.",
        reply_markup=reports_keyboard()
    )


@router.callback_query(F.data == "report_check")
async def report_check(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ دسترسی ندارید.", show_alert=True)
        return

    async with AsyncSessionLocal() as session:
        group = await session.scalar(
            select(ReportGroup)
            .where(ReportGroup.is_active.is_(True))
            .order_by(ReportGroup.id.desc())
        )

        if not group:
            await callback.answer("گروهی ثبت نشده است.", show_alert=True)
            return

        try:
            chat = await callback.bot.get_chat(group.chat_id)
            member = await callback.bot.get_chat_member(
                group.chat_id,
                callback.bot.id
            )

            if chat.type != "supergroup" or not chat.is_forum:
                await callback.answer(
                    "گروه یا قابلیت Topics در دسترس نیست.",
                    show_alert=True
                )
                return

            if (
                member.status != "administrator"
                or not getattr(member, "can_manage_topics", False)
            ):
                await callback.answer(
                    "دسترسی مدیریت تاپیک‌ها وجود ندارد.",
                    show_alert=True
                )
                return

        except Exception:
            await callback.answer(
                "اتصال گروه برقرار نیست.",
                show_alert=True
            )
            return

        topics = list(
            (await session.scalars(
                select(ReportTopic).where(
                    ReportTopic.group_id == group.id
                )
            )).all()
        )

    await edit_admin_panel(
        callback,
        "✅ اتصال گروه گزارش‌ها برقرار است.\n\n"
        f"📌 گروه: {chat.title}\n"
        f"🆔 Chat ID: {group.chat_id}\n"
        f"📂 تاپیک‌های ثبت‌شده: {len(topics)}",
        reports_keyboard()
    )

@router.callback_query(F.data == "report_topics")
async def report_topics(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ دسترسی ندارید.", show_alert=True); return
    async with AsyncSessionLocal() as session:
        group = await session.scalar(select(ReportGroup).where(ReportGroup.is_active.is_(True)).order_by(ReportGroup.id.desc()))
        topics = list((await session.scalars(select(ReportTopic).where(ReportTopic.group_id == group.id).order_by(ReportTopic.id))).all()) if group else []
    text = "📋 تاپیک‌های گروه گزارش‌ها\n\n" + ("\n".join(f"{t.topic_name} | Thread ID: {t.message_thread_id}" for t in topics) if topics else "گروه یا تاپیکی ثبت نشده است.")
    await edit_admin_panel(callback, text, reports_keyboard())

@router.callback_query(F.data == "report_group_disconnect")
async def report_group_disconnect(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ دسترسی ندارید.", show_alert=True); return
    async with AsyncSessionLocal() as session:
        group = await session.scalar(select(ReportGroup).where(ReportGroup.is_active.is_(True)).order_by(ReportGroup.id.desc()))
        if group:
            group.is_active = False
            await session.commit()
    await edit_admin_panel(callback, "✅ اتصال گروه گزارش‌ها قطع شد. تاپیک‌های قبلی حذف نشدند.", reports_keyboard())
