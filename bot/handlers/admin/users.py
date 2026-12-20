
from datetime import datetime, timedelta, timezone

from aiogram import Router, F
from aiogram.types import CallbackQuery, Message
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext

from sqlalchemy import select, func, update

from backend.database import AsyncSessionLocal
from backend.models.user import User
from backend.models.subscription import Subscription
from backend.models.wallet_transaction import WalletTransaction

from backend.config import is_admin
from bot.handlers.admin.user_states import UserAdminStates

from bot.keyboards.admin_users import (
    users_menu_keyboard,
    user_result_keyboard,
    user_profile_keyboard,
    user_stats_keyboard,
    back_to_profile_keyboard,
)

router = Router()


def utc_now():
    return datetime.now(timezone.utc)


def format_date(value):
    if not value:
        return "ثبت نشده"
    return value.strftime("%Y/%m/%d - %H:%M")


async def get_user(session, telegram_id):
    result = await session.execute(
        select(User).where(User.telegram_id == telegram_id)
    )
    return result.scalar_one_or_none()


@router.callback_query(F.data == "admin:users")
async def users_menu(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ دسترسی ندارید.", show_alert=True)
        return

    await state.clear()

    await callback.message.edit_text(
        "👥 مدیریت کاربران\n\n"
        "لطفاً یکی از گزینه‌های زیر را انتخاب کنید:",
        reply_markup=users_menu_keyboard()
    )
    await callback.answer()


# -------------------------
# Search user
# -------------------------

@router.callback_query(F.data == "admin:user_search")
async def start_user_search(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ دسترسی ندارید.", show_alert=True)
        return

    await state.set_state(UserAdminStates.waiting_for_chat_id)

    await callback.message.edit_text(
        "🔎 جستجوی کاربر\n\n"
        "لطفاً Chat ID یا Telegram ID کاربر را ارسال کنید:"
    )
    await callback.answer()


@router.message(StateFilter(UserAdminStates.waiting_for_chat_id))
async def search_user(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        await state.clear()
        return

    raw_id = (message.text or "").strip()

    if not raw_id.isdigit():
        await message.answer("❌ شناسه باید فقط شامل عدد باشد.")
        return

    telegram_id = int(raw_id)

    async with AsyncSessionLocal() as session:
        user = await get_user(session, telegram_id)

        if not user:
            await message.answer(
                "❌ کاربری با این شناسه در دیتابیس ربات پیدا نشد."
            )
            return

        await message.answer(
            "✅ کاربر پیدا شد:",
            reply_markup=user_result_keyboard(user)
        )

    await state.clear()


# -------------------------
# User profile
# -------------------------

@router.callback_query(F.data.startswith("admin:user:"))
async def show_user_profile(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ دسترسی ندارید.", show_alert=True)
        return

    telegram_id = int(callback.data.split(":")[-1])

    async with AsyncSessionLocal() as session:
        user = await get_user(session, telegram_id)

        if not user:
            await callback.answer("کاربر پیدا نشد.", show_alert=True)
            return

        subscriptions_result = await session.execute(
            select(Subscription).where(
                Subscription.user_id == user.id
            )
        )
        subscriptions = subscriptions_result.scalars().all()

        total_purchases = len([
            item for item in subscriptions
            if item.status in ("active", "expired", "completed")
        ])

        total_purchase_amount = sum(
            item.price or 0
            for item in subscriptions
            if item.status in ("active", "expired", "completed")
        )

        created = user.created_at
        membership_days = (
            max(0, (utc_now() - created.replace(tzinfo=timezone.utc)).days)
            if created else 0
        )

        status = "🟢 فعال" if user.is_active else "🔴 مسدود"

        text = (
            "👤 پرونده کاربر\n\n"
            f"🆔 Chat ID: `{user.telegram_id}`\n"
            f"👤 نام: {user.full_name or 'ثبت نشده'}\n"
            f"🔗 Username: @{user.username or 'ندارد'}\n"
            f"📅 تاریخ عضویت: {format_date(created)}\n"
            f"⏳ مدت عضویت: {membership_days} روز\n"
            f"💰 موجودی: {user.balance:,} تومان\n"
            f"🛒 تعداد خرید: {total_purchases}\n"
            f"💵 مجموع خرید: {total_purchase_amount:,} تومان\n"
            f"📌 وضعیت: {status}"
        )

        await callback.message.edit_text(
            text,
            parse_mode="Markdown",
            reply_markup=user_profile_keyboard(user)
        )

    await callback.answer()


# -------------------------
# Purchased products
# -------------------------

@router.callback_query(F.data.startswith("admin:user_products:"))
async def user_products(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ دسترسی ندارید.", show_alert=True)
        return

    telegram_id = int(callback.data.split(":")[-1])

    async with AsyncSessionLocal() as session:
        user = await get_user(session, telegram_id)

        if not user:
            await callback.answer("کاربر پیدا نشد.", show_alert=True)
            return

        result = await session.execute(
            select(Subscription)
            .where(Subscription.user_id == user.id)
            .order_by(Subscription.created_at.desc())
        )
        subscriptions = result.scalars().all()

        if not subscriptions:
            text = "📦 این کاربر هنوز محصولی خریداری نکرده است."
        else:
            lines = ["📦 محصولات و سرویس‌های کاربر\n"]

            for index, item in enumerate(subscriptions, start=1):
                lines.append(
                    f"{index}. {item.plan_name}\n"
                    f"   وضعیت: {item.status}\n"
                    f"   حجم: {item.traffic_limit_gb} GB\n"
                    f"   قیمت: {(item.price or 0):,} تومان\n"
                    f"   تاریخ: {format_date(item.created_at)}"
                )

            text = "\n\n".join(lines)

        await callback.message.edit_text(
            text,
            reply_markup=back_to_profile_keyboard(telegram_id)
        )

    await callback.answer()


# -------------------------
# Block / Unblock
# -------------------------

@router.callback_query(F.data.startswith("admin:user_block:"))
async def toggle_user_block(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ دسترسی ندارید.", show_alert=True)
        return

    telegram_id = int(callback.data.split(":")[-1])

    async with AsyncSessionLocal() as session:
        user = await get_user(session, telegram_id)

        if not user:
            await callback.answer("کاربر پیدا نشد.", show_alert=True)
            return

        user.is_active = not user.is_active
        await session.commit()

        status = "مسدود شد" if not user.is_active else "آزاد شد"

    await callback.answer(f"کاربر {status}.", show_alert=True)

    # نمایش مجدد پرونده کاربر
    await show_user_profile(
        callback
    )


# -------------------------
# Manual wallet charge
# -------------------------

@router.callback_query(F.data.startswith("admin:user_charge:"))
async def start_manual_charge(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ دسترسی ندارید.", show_alert=True)
        return

    telegram_id = int(callback.data.split(":")[-1])

    await state.update_data(charge_telegram_id=telegram_id)
    await state.set_state(UserAdminStates.waiting_for_charge_amount)

    await callback.message.edit_text(
        "💰 شارژ دستی حساب\n\n"
        "مبلغ شارژ را به تومان وارد کنید:\n"
        "مثال: 50000",
        reply_markup=back_to_profile_keyboard(telegram_id)
    )
    await callback.answer()


@router.message(StateFilter(UserAdminStates.waiting_for_charge_amount))
async def process_manual_charge(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        await state.clear()
        return

    raw_amount = (message.text or "").strip().replace(",", "")

    if not raw_amount.isdigit() or int(raw_amount) <= 0:
        await message.answer("❌ مبلغ نامعتبر است. فقط عدد مثبت وارد کنید.")
        return

    amount = int(raw_amount)
    data = await state.get_data()
    telegram_id = data.get("charge_telegram_id")

    if not telegram_id:
        await state.clear()
        await message.answer("❌ اطلاعات عملیات پیدا نشد.")
        return

    async with AsyncSessionLocal() as session:
        user = await get_user(session, telegram_id)

        if not user:
            await state.clear()
            await message.answer("❌ کاربر پیدا نشد.")
            return

        user.balance += amount

        transaction = WalletTransaction(
            user_id=user.id,
            amount=amount,
            transaction_type="admin_credit",
            reference_id=None,
            description=f"شارژ دستی توسط مدیر {message.from_user.id}"
        )

        session.add(transaction)
        await session.commit()

        new_balance = user.balance

    await state.clear()

    await message.answer(
        "✅ شارژ حساب با موفقیت انجام شد.\n\n"
        f"🆔 کاربر: {telegram_id}\n"
        f"💰 مبلغ شارژ: {amount:,} تومان\n"
        f"💳 موجودی جدید: {new_balance:,} تومان"
    )

    await message.bot.send_message(
        chat_id=telegram_id,
        text=(
            "✅ موجودی کیف پول شما شارژ شد.\n\n"
            f"💰 مبلغ افزوده‌شده: {amount:,} تومان\n"
            f"💳 موجودی جدید: {new_balance:,} تومان"
        ),
    )

@router.callback_query(F.data.startswith("admin:user_deduct:"))
async def start_manual_deduction(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ دسترسی ندارید.", show_alert=True); return
    telegram_id = int(callback.data.split(":")[-1])
    await state.update_data(deduct_telegram_id=telegram_id)
    await state.set_state(UserAdminStates.waiting_for_deduction_amount)
    await callback.message.edit_text("➖ کسر دستی موجودی\n\nمبلغ کسر را به تومان وارد کنید:", reply_markup=back_to_profile_keyboard(telegram_id))
    await callback.answer()

@router.message(StateFilter(UserAdminStates.waiting_for_deduction_amount))
async def process_manual_deduction(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        await state.clear(); return
    raw_amount = (message.text or "").strip().replace(",", "")
    if not raw_amount.isdigit() or int(raw_amount) <= 0:
        await message.answer("❌ مبلغ نامعتبر است."); return
    amount = int(raw_amount)
    data = await state.get_data(); telegram_id = data.get("deduct_telegram_id")
    async with AsyncSessionLocal() as session:
        user = await get_user(session, telegram_id)
        if not user:
            await state.clear(); await message.answer("❌ کاربر پیدا نشد."); return
        if (user.balance or 0) < amount:
            await message.answer(f"❌ موجودی کافی نیست. موجودی فعلی: {(user.balance or 0):,} تومان"); return
        user.balance -= amount
        session.add(WalletTransaction(user_id=user.id, amount=-amount, transaction_type="admin_debit", description=f"کسر دستی توسط مدیر {message.from_user.id}"))
        await session.commit()
        new_balance = user.balance
    await state.clear()
    await message.answer(f"✅ کسر موجودی انجام شد.\n💰 مبلغ کسر: {amount:,} تومان\n💳 موجودی جدید: {new_balance:,} تومان")
    await message.bot.send_message(telegram_id, f"➖ از کیف پول شما {amount:,} تومان کسر شد.\n💳 موجودی جدید: {new_balance:,} تومان")


# -------------------------
# User statistics
# -------------------------

@router.callback_query(F.data == "admin:user_stats")
async def user_stats_menu(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ دسترسی ندارید.", show_alert=True)
        return

    await callback.message.edit_text(
        "📊 آمار کاربران\n\n"
        "بازه مورد نظر را انتخاب کنید:",
        reply_markup=user_stats_keyboard()
    )
    await callback.answer()


@router.callback_query(F.data.startswith("admin:stats:"))
async def show_user_stats(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ دسترسی ندارید.", show_alert=True)
        return

    period = callback.data.split(":")[-1]

    now = utc_now()

    if period == "day":
        start = now - timedelta(days=1)
        title = "امروز (۲۴ ساعت اخیر)"
    elif period == "week":
        start = now - timedelta(days=7)
        title = "۷ روز اخیر"
    elif period == "month":
        start = now - timedelta(days=30)
        title = "۳۰ روز اخیر"
    elif period == "all":
        start = None
        title = "آمار کلی"
    else:
        await callback.answer("بازه نامعتبر است.", show_alert=True)
        return

    async with AsyncSessionLocal() as session:
        total_result = await session.execute(
            select(func.count(User.id))
        )
        total_users = total_result.scalar_one() or 0

        active_result = await session.execute(
            select(func.count(User.id)).where(User.is_active.is_(True))
        )
        active_users = active_result.scalar_one() or 0

        blocked_result = await session.execute(
            select(func.count(User.id)).where(User.is_active.is_(False))
        )
        blocked_users = blocked_result.scalar_one() or 0

        new_users_query = select(func.count(User.id))

        if start is not None:
            new_users_query = new_users_query.where(
                User.created_at >= start
            )

        new_result = await session.execute(new_users_query)
        new_users = new_result.scalar_one() or 0

        text = (
            f"📊 گزارش کاربران - {title}\n\n"
            f"👥 کل کاربران ثبت‌شده: {total_users:,}\n"
            f"🆕 اعضای جدید در این بازه: {new_users:,}\n"
            f"🟢 کاربران فعال: {active_users:,}\n"
            f"🔴 کاربران مسدود: {blocked_users:,}\n"
        )

    await callback.message.edit_text(
        text,
        reply_markup=user_stats_keyboard()
    )
    await callback.answer()
