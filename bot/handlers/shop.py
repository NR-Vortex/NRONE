
import re
import random
import asyncio
from io import BytesIO
from datetime import datetime, timedelta, timezone
from urllib.parse import quote
from zoneinfo import ZoneInfo
from pathlib import Path

from html import escape

from aiogram import Router, F
from aiogram.types import (
    CallbackQuery,
    Message,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    ReplyKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardRemove,
    ReplyParameters,
    FSInputFile,
)
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from sqlalchemy import select, func

from backend.database import AsyncSessionLocal
from backend.models import (
    Product, User, Subscription, PaymentMethod, Referral, ReferralSettings, DiceSettings, DicePlay, SupportTicket, ProductCategory,
)
from backend.config import settings
from bot.keyboards.main import main_keyboard, subscription_keyboard, test_account_keyboard, dice_game_keyboard
from bot.services.reporting import report_event


router = Router()
pending_payment_orders = {}
dice_players = set()

class WalletStates(StatesGroup):
    waiting_amount = State()

class TicketStates(StatesGroup):
    waiting_message = State()


@router.callback_query(F.data == "lucky_dice")
async def lucky_dice_handler(callback: CallbackQuery):
    await callback.answer()
    try:
        await callback.message.delete()
    except Exception:
        pass
    await callback.message.answer(
        "🔥 با تاس شانس، شانس خود را برای دریافت جایزه امتحان کنید. 💎\n\n"
        "🎲 اگر عدد ۶ بیاید، یکی از جوایز فعال به‌صورت تصادفی به کیف پول شما اضافه می‌شود.",
        reply_markup=dice_game_keyboard(),
    )


@router.callback_query(F.data == "play_dice")
async def play_dice_handler(callback: CallbackQuery):
    user_id = callback.from_user.id
    if user_id in dice_players:
        await callback.answer("🎲 بازی قبلی شما هنوز در حال اجراست.", show_alert=True)
        return
    dice_players.add(user_id)
    try:
        from datetime import date
        async with AsyncSessionLocal() as session:
            user = await session.scalar(select(User).where(User.telegram_id == user_id))
            if user is None:
                await callback.answer("حساب کاربری پیدا نشد.", show_alert=True)
                return
            played = await session.scalar(select(DicePlay).where(DicePlay.user_id == user.id, DicePlay.play_date == date.today()))
            if played is not None:
                await callback.answer("🎲 شما امروز یک‌بار بازی کرده‌اید. فردا دوباره امتحان کنید.", show_alert=True)
                return
        await callback.answer("🎲 تاس در حال انداختن است...")
        dice_message = await callback.bot.send_dice(chat_id=user_id, emoji="🎲")
        await asyncio.sleep(4)
        dice_value = dice_message.dice.value
        prize = 0
        if dice_value == 6:
            async with AsyncSessionLocal() as session:
                dice_settings = await session.scalar(select(DiceSettings).limit(1))
                prizes = [
                    dice_settings.prize_1 if dice_settings else 3000,
                    dice_settings.prize_2 if dice_settings else 5000,
                ]
                user = await session.scalar(select(User).where(User.telegram_id == user_id))
                if user is None:
                    await callback.bot.send_message(user_id, "❌ حساب کاربری شما پیدا نشد.")
                else:
                    prize = random.choice(prizes)
                    user.balance = (user.balance or 0) + prize
                    await session.commit()
                    await callback.bot.send_message(
                        user_id,
                        f"🎉 تبریک! عدد تاس شما ۶ شد! 🏆\n\n💰 جایزه: {prize:,} تومان\n✅ به کیف پول شما اضافه شد.",
                    )
                if user is not None:
                    session.add(DicePlay(user_id=user.id, play_date=date.today(), dice_value=dice_value, prize=prize))
                    await session.commit()
        else:
            async with AsyncSessionLocal() as session:
                user = await session.scalar(select(User).where(User.telegram_id == user_id))
                if user:
                    session.add(DicePlay(user_id=user.id, play_date=date.today(), dice_value=dice_value, prize=0))
                    await session.commit()
            await callback.bot.send_message(user_id, "🔴 این بار برنده نشدید! دوباره شانس خود را امتحان کنید.")
        await callback.bot.send_message(user_id, "برای بازی دوباره:", reply_markup=dice_game_keyboard())
    finally:
        dice_players.discard(user_id)


@router.message(F.text.startswith("/setdiceprizes"))
async def set_dice_prizes(message: Message):
    if message.from_user.id not in settings.admin_ids_list:
        await message.answer("⛔ دسترسی ندارید.")
        return
    try:
        parts = (message.text or "").split()
        prize_1, prize_2 = int(parts[1]), int(parts[2])
        if prize_1 <= 0 or prize_2 <= 0:
            raise ValueError
    except (IndexError, ValueError):
        await message.answer("فرمت صحیح:\n/setdiceprizes 3000 5000")
        return
    async with AsyncSessionLocal() as session:
        dice_settings = await session.scalar(select(DiceSettings).limit(1))
        if dice_settings is None:
            dice_settings = DiceSettings(prize_1=prize_1, prize_2=prize_2)
            session.add(dice_settings)
        else:
            dice_settings.prize_1 = prize_1
            dice_settings.prize_2 = prize_2
        await session.commit()
    await message.answer(f"✅ جوایز تغییر کرد: {prize_1:,} و {prize_2:,} تومان")


def referral_keyboard(link: str):
    share_url = "https://t.me/share/url?url=" + quote(link, safe="") + "&text=" + quote("🎁 با لینک من در NRONE ثبت‌نام کن", safe="")
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📤 دعوت از دوستان", url=share_url)],
        [InlineKeyboardButton(text="🏠 بازگشت به منوی اصلی", callback_data="back_main")],
    ])


@router.callback_query(F.data == "referral")
async def referral_handler(callback: CallbackQuery):
    await callback.answer()
    async with AsyncSessionLocal() as session:
        user = await session.scalar(select(User).where(User.telegram_id == callback.from_user.id))
        if user is None:
            await callback.answer("حساب کاربری شما پیدا نشد.", show_alert=True)
            return
        settings_row = await session.scalar(select(ReferralSettings).limit(1))
        percent = settings_row.reward_percent if settings_row else 5
        invited_count = await session.scalar(select(func.count(Referral.id)).where(Referral.inviter_id == user.id)) or 0
        successful_count = await session.scalar(select(func.count(Referral.id)).where(Referral.inviter_id == user.id, Referral.is_rewarded.is_(True))) or 0
        month_ago = datetime.now(timezone.utc) - timedelta(days=30)
        monthly_total = await session.scalar(select(func.coalesce(func.sum(Referral.total_purchase_amount), 0)).where(Referral.inviter_id == user.id, Referral.is_rewarded.is_(True), Referral.created_at >= month_ago)) or 0
    bot_user = await callback.bot.get_me()
    link = f"https://t.me/{bot_user.username}?start=ref_{callback.from_user.id}"
    text = ("🎁 معرفی به دوستان\n\n" f"با دعوت دوستان، {percent}٪ از اولین خرید موفق آن‌ها را دریافت می‌کنید.\n\n" f"🔗 لینک دعوت شما:\n{link}\n\n" f"👥 تعداد دعوت‌شده‌ها: {invited_count}\n" f"✅ خریدهای موفق: {successful_count}\n" f"💰 مجموع خرید دعوت‌شده‌ها در ۳۰ روز اخیر: {monthly_total:,} تومان")
    try:
        await callback.message.delete()
    except Exception:
        pass
    await callback.bot.send_photo(chat_id=callback.from_user.id, photo=FSInputFile(Path(__file__).resolve().parents[2] / "assets" / "images" / "multi_location.webp.png"), caption=text, reply_markup=referral_keyboard(link))


async def reward_referrer(session, invited_telegram_id: int, purchase_amount: int):
    referral = await session.scalar(select(Referral).join(User, Referral.invited_id == User.id).where(User.telegram_id == invited_telegram_id, Referral.is_rewarded.is_(False)))
    if referral is None:
        return 0
    settings_row = await session.scalar(select(ReferralSettings).limit(1))
    if settings_row and not settings_row.is_active:
        return 0
    percent = settings_row.reward_percent if settings_row else 5
    inviter = await session.get(User, referral.inviter_id)
    if inviter is None:
        return 0
    reward = max(0, int(purchase_amount) * percent // 100)
    inviter.balance = (inviter.balance or 0) + reward
    referral.is_rewarded = True
    referral.total_purchase_amount = int(purchase_amount)
    return reward


def support_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📝 ثبت تیکت", callback_data="support_ticket")],
        [InlineKeyboardButton(
            text="💬 پیام مستقیم",
            url="https://t.me/NroneSupport"
        )],
        [InlineKeyboardButton(
            text="🏠 بازگشت به منوی اصلی",
            callback_data="back_main"
        )],
    ])


@router.callback_query(F.data == "support")
async def support_handler(callback: CallbackQuery):
    await callback.answer()
    text = (
        "👍 درود خدمت مشتری‌های عزیز NR ONE\n"
        "لطفاً به سؤال‌های متداول دقت کنید بعد به پشتیبان‌های دکتر پیام بدید 🙏\n\n"
        "🖥 اشتراک شما آی‌پی ثابت و تانل هست؟ سرویس‌های ما آی‌پی ثابت تخصصی هست؛ "
        "تانل هوشمند مخصوص سخت‌ترین شرایط اختلال و نت ملی، پرسرعت و بدون قطعی 🔥\n\n"
        "📌 برای مشکل در پرداخت و ... آیدی پشتیبان همراه با شماره کارت یا لینک درگاه براتون ارسال شده؛ "
        "لطفاً به اون آیدی پیام بدید، خیلی سریع بررسی میشه 🟢\n\n"
        "⭐️ برای مشکل در اتصال لطفاً دقت کنید برنامه‌ای که استفاده می‌کنید V2Box نباشه. "
        "از برنامه‌های بخش آموزش استفاده کنید و قبل از پیام دادن به پشتیبانی، "
        "از اتصال اینترنت خودتون اطمینان حاصل کنید 🛡\n\n"
        "☎️ در صورت سؤال‌های بیشتر از طریق دکمه زیر به پشتیبان پیام بدید 😎\n"
        "در صورت ریپورت بودن، تیکت ارسال کنید."
    )
    try:
        await callback.message.delete()
    except Exception:
        pass
    await callback.bot.send_message(
        chat_id=callback.from_user.id,
        text=text,
        reply_markup=support_keyboard(),
        parse_mode="Markdown"
    )

@router.callback_query(F.data == "support_ticket")
async def support_ticket_handler(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    await state.set_state(TicketStates.waiting_message)
    await callback.message.answer("📝 متن مشکل خود را ارسال کنید تا تیکت ثبت شود:")

@router.message(TicketStates.waiting_message)
async def ticket_message_handler(message: Message, state: FSMContext):
    async with AsyncSessionLocal() as session:
        user = await session.scalar(select(User).where(User.telegram_id == message.from_user.id))
        if user is None:
            await state.clear(); await message.answer("❌ حساب کاربری پیدا نشد."); return
        session.add(SupportTicket(user_id=user.id, message=(message.text or "").strip()))
        await session.commit()
    await state.clear(); await message.answer("✅ تیکت شما ثبت شد. منتظر پاسخ پشتیبانی باشید.")
    await report_event(message.bot, "users", "تیکت جدید پشتیبانی", **{"کاربر": message.from_user.id, "متن": (message.text or "")[:500]})


@router.callback_query(F.data == "test_account")
async def test_account_handler(callback: CallbackQuery):
    await callback.answer()
    try:
        await callback.message.delete()
    except Exception:
        pass
    await callback.bot.send_message(
        chat_id=callback.from_user.id,
        text=(
        "🧪 دریافت اکانت تست NR TEAM\n\n"
            "لطفاً نوع اکانت تست خود را انتخاب کنید:"
        ),
        reply_markup=test_account_keyboard(),
    )


@router.callback_query(F.data.in_({"test_static", "test_multi"}))
async def test_service_handler(callback: CallbackQuery):
    await callback.answer(
        "ساخت اکانت تست پس از اتصال پنل 3x-ui فعال می‌شود.",
        show_alert=True,
    )


async def get_payment_methods():
    async with AsyncSessionLocal() as session:
        result = await session.scalars(
            select(PaymentMethod)
            .where(PaymentMethod.is_active.is_(True))
            .order_by(PaymentMethod.sort_order, PaymentMethod.id)
        )
        return result.all()


async def payment_methods_keyboard():
    methods = await get_payment_methods()
    buttons = [[InlineKeyboardButton(
        text=method.title,
        callback_data=f"select_payment_{method.id}"
    )] for method in methods]
    buttons.append([
        InlineKeyboardButton(text="🔙 بازگشت", callback_data="cancel_invoice_request")
    ])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


@router.callback_query(F.data == "reseller")
async def reseller_handler(callback: CallbackQuery):
    await callback.answer("🚧 این بخش به‌زودی فعال می‌شود.", show_alert=True)


def service_status(subscription: Subscription) -> str:
    if subscription.status != "active":
        return "🔴"
    total = subscription.traffic_limit_gb or 0
    used = (subscription.used_traffic_bytes or 0) / (1024 ** 3)
    expires = subscription.expires_at
    if expires:
        if expires.tzinfo is None:
            expires = expires.replace(tzinfo=timezone.utc)
        if expires <= datetime.now(timezone.utc):
            return "🔴"
    if total <= 0 or used >= total:
        return "🔴"
    return "🟡" if total - used <= total / 2 else "🟢"


@router.callback_query(F.data == "my_services")
async def my_services_handler(callback: CallbackQuery):
    await callback.answer()
    async with AsyncSessionLocal() as session:
        user = await session.scalar(select(User).where(User.telegram_id == callback.from_user.id))
        if user is None:
            await callback.answer("❌ حساب کاربری شما پیدا نشد.", show_alert=True)
            return
        services = (await session.scalars(
            select(Subscription).where(
                Subscription.user_id == user.id,
                Subscription.status != "pending",
            ).order_by(Subscription.created_at.desc())
        )).all()
    buttons = [[InlineKeyboardButton(
        text=f"{service_status(service)} {service.plan_name}",
        callback_data=f"service_{service.id}",
    )] for service in services]
    buttons.append([InlineKeyboardButton(text="🏠 بازگشت به منوی اصلی", callback_data="back_main")])
    await callback.message.edit_text(
        "👑 برای مشاهده اطلاعات سرویس‌های شما در دکتر VPN روی محصول کلیک کنید ✅" if services else "📦 هنوز سرویسی برای شما ثبت نشده است.",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons),
    )


@router.callback_query(F.data.startswith("service_"))
async def service_details_handler(callback: CallbackQuery):
    await callback.answer()
    try:
        service_id = int(callback.data.split("_", 1)[1])
    except (ValueError, IndexError):
        await callback.answer("شناسه سرویس نامعتبر است.", show_alert=True)
        return
    async with AsyncSessionLocal() as session:
        user = await session.scalar(select(User).where(User.telegram_id == callback.from_user.id))
        service = await session.scalar(select(Subscription).where(Subscription.id == service_id, Subscription.user_id == user.id if user else False))
    if service is None:
        await callback.answer("❌ سرویس موردنظر پیدا نشد.", show_alert=True)
        return
    total = service.traffic_limit_gb or 0
    used = (service.used_traffic_bytes or 0) / (1024 ** 3)
    remaining = max(total - used, 0)
    expires = service.expires_at.strftime("%Y-%m-%d %H:%M") if service.expires_at else "نامشخص"
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔄 تمدید همین سرویس", callback_data=f"renew_{service.id}")],
        [InlineKeyboardButton(text="🛒 خرید محصول جدید", callback_data="static_ip")],
        [InlineKeyboardButton(text="🔙 بازگشت به سرویس‌ها", callback_data="my_services")],
    ])
    await callback.message.edit_text(
        f"📡 اطلاعات سرویس شما\n\n📦 محصول: {service.plan_name}\n"
        f"📊 حجم کل: {total:.2f} گیگابایت\n📥 مصرف‌شده: {used:.2f} گیگابایت\n"
        f"📤 باقی‌مانده: {remaining:.2f} گیگابایت\n📅 انقضا: {expires}\n"
        f"📍 وضعیت: {service_status(service)}",
        reply_markup=keyboard,
    )


@router.callback_query(F.data.startswith("renew_"))
async def renew_service_handler(callback: CallbackQuery):
    from backend.services.payment_service import create_renewal_order, show_payment_methods
    try:
        subscription_id = int(callback.data.split("_", 1)[1])
        async with AsyncSessionLocal() as session:
            order = await create_renewal_order(session, callback.from_user.id, subscription_id)
            await session.commit()
        await callback.answer()
        await show_payment_methods(callback.message, "renew", order.id)
    except ValueError as exc:
        await callback.answer(str(exc), show_alert=True)


@router.callback_query(F.data == "wallet")
async def wallet_handler(callback: CallbackQuery):
    await callback.answer()
    telegram_id = callback.from_user.id

    async with AsyncSessionLocal() as session:
        user = await session.scalar(
            select(User).where(User.telegram_id == telegram_id)
        )

        if not user:
            await callback.answer("❌ اطلاعات حساب شما پیدا نشد.", show_alert=True)
            return

        balance = getattr(user, "balance", 0) or 0
        services_count = await session.scalar(
            select(func.count(Subscription.id)).where(
                Subscription.user_id == user.id,
                Subscription.status != "pending",
            )
        )
        join_date = getattr(user, "created_at", None)
        join_date_text = join_date.strftime("%Y/%m/%d") if join_date else "نامشخص"

    now = datetime.now(ZoneInfo("Asia/Tehran"))
    text = (
        "👨🏻‍💻 اطلاعات حساب کاربری شما:\n\n"
        f"💰 موجودی: {balance:,} تومان\n\n"
        f"🕴🏻 آیدی عددی: {telegram_id}\n"
        f"🛍 تعداد سرویس‌ها: {services_count or 0}\n"
        f"🗓 تاریخ ورود به بات: {join_date_text}\n\n"
        f"📆 {now.strftime('%Y/%m/%d %H:%M:%S')}"
    )
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💳 افزایش موجودی", callback_data="increase_balance")],
        [InlineKeyboardButton(text="🎁 اعمال کد هدیه", callback_data="gift_code")],
        [InlineKeyboardButton(text="🏠 بازگشت به منوی اصلی", callback_data="back_main")],
    ])
    try:
        await callback.message.delete()
    except Exception:
        pass
    await callback.bot.send_message(
        chat_id=telegram_id,
        text=text,
        reply_markup=keyboard
    )


@router.callback_query(F.data == "increase_balance")
async def increase_balance_handler(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    await state.set_state(WalletStates.waiting_amount)
    await callback.message.answer("💰 مبلغ شارژ را به‌صورت پیام وارد کنید تا روش‌های پرداخت فعال نمایش داده شود.")

@router.message(WalletStates.waiting_amount)
async def wallet_amount_handler(message: Message, state: FSMContext):
    try:
        amount = int((message.text or "").replace(",", "").strip())
        if amount <= 0: raise ValueError
    except ValueError:
        await message.answer("❌ مبلغ باید یک عدد مثبت باشد."); return
    from backend.services.payment_service import create_wallet_deposit, show_payment_methods
    async with AsyncSessionLocal() as session:
        deposit = await create_wallet_deposit(session, message.from_user.id, amount)
        await session.commit()
    await state.clear()
    await show_payment_methods(message, "wallet", deposit.id)


@router.callback_query(F.data == "gift_code")
async def gift_code_handler(callback: CallbackQuery):
    await callback.answer()
    await callback.message.answer("🎁 بخش اعمال کد هدیه به‌زودی فعال می‌شود.")


@router.callback_query(F.data == "tutorial")
async def tutorial_handler(callback: CallbackQuery):
    await callback.answer()
    await callback.message.edit_text(
        "📚 لطفاً سیستم‌عامل خود را برای مشاهده آموزش انتخاب کنید:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🍎 آموزش آیفون (iOS)", callback_data="tutorial_ios")],
            [InlineKeyboardButton(text="🤖 آموزش اندروید", callback_data="tutorial_android")],
            [InlineKeyboardButton(text="💻 آموزش ویندوز", callback_data="tutorial_windows")],
            [InlineKeyboardButton(text="🔙 بازگشت", callback_data="back_main")],
        ])
    )


@router.callback_query(F.data == "tutorial_ios")
async def tutorial_ios_handler(callback: CallbackQuery):
    await callback.answer()
    await callback.message.edit_text(
        "🍏 بهترین اپلیکیشن آیفون 🍏\n\n"
        "📌 لینک دانلود اصلی 👇\n"
        "https://apps.apple.com/app/streisand/id6450534064\n\n"
        "لطفاً گزینه موردنظر را انتخاب نمایید:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="📥 دانلود Streisand", url="https://apps.apple.com/app/streisand/id6450534064")],
            [InlineKeyboardButton(text="🎬 ویدیوی آموزش آیفون", callback_data="tutorial_ios_video")],
            [InlineKeyboardButton(text="🔙 بازگشت به آموزش", callback_data="tutorial")],
        ])
    )


@router.callback_query(F.data.in_({"tutorial_android", "tutorial_windows"}))
async def tutorial_platform_handler(callback: CallbackQuery):
    await callback.answer()
    if callback.data == "tutorial_android":
        text = (
            "🏳 بهترین اپلیکیشن اندرویدی 🤖\n\n"
            "📌 لینک دانلود اصلی 👇\n\n"
            "https://github.com/2dust/v2rayNG/releases/download/2.3.15/"
            "v2rayNG_2.3.15_universal.apk"
        )
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(
                text="📥 دانلود v2rayNG",
                url="https://github.com/2dust/v2rayNG/releases/download/2.3.15/v2rayNG_2.3.15_universal.apk"
            )],
            [InlineKeyboardButton(text="🔙 بازگشت به آموزش", callback_data="tutorial")],
        ])
    else:
        text = (
            "💻 بهترین برنامه ویندوز HAPP 🖥\n\n"
            "📱 لینک دانلود اصلی برنامه HAPP ویندوز 👇\n\n"
            "https://www.happ.su/main"
        )
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="📥 دانلود HAPP ویندوز", url="https://www.happ.su/main")],
            [InlineKeyboardButton(text="🔙 بازگشت به آموزش", callback_data="tutorial")],
        ])
    await callback.message.edit_text(
        text,
        reply_markup=keyboard
    )


@router.callback_query(F.data == "tutorial_ios_video")
async def tutorial_ios_video_handler(callback: CallbackQuery):
    await callback.answer(
        "ویدیوی آموزش آیفون هنوز در assets پروژه قرار نگرفته است.",
        show_alert=True
    )


def build_subscription_qr_image(subscription_link: str) -> BytesIO:
    """Place the user's subscription QR inside the NRONE template's white box."""
    import qrcode
    from PIL import Image

    template_path = (
        Path(__file__).resolve().parents[2]
        / "assets"
        / "images"
        / "subscription_template.png"
    )
    if not template_path.is_file():
        raise FileNotFoundError(f"Subscription template not found: {template_path}")

    template = Image.open(template_path).convert("RGBA")
    qr = qrcode.make(subscription_link).convert("RGBA")
    panel_left, panel_top = 238, 648
    panel_right, panel_bottom = 914, 1241
    panel_width = panel_right - panel_left
    panel_height = panel_bottom - panel_top
    qr_size = min(panel_width, panel_height) - 48
    qr.thumbnail((qr_size, qr_size), Image.Resampling.LANCZOS)
    x = panel_left + (panel_width - qr.width) // 2
    y = panel_top + (panel_height - qr.height) // 2
    template.alpha_composite(qr, (x, y))

    output = BytesIO()
    output.name = "subscription_qr.png"
    template.convert("RGB").save(output, format="PNG")
    output.seek(0)
    return output


async def send_subscription_success(bot, user_id, username, subscription_link):
    """Send the approved subscription text and QR template to the user."""
    qr_image = build_subscription_qr_image(subscription_link)
    text = (
        "🔑 اشتراک شما با موفقیت ساخته شد.\n"
        "👤 نام کاربری شما :\n"
        f"`{username}`\n\n"
        "🔗 لینک اشتراک شما:\n\n"
        f"`{subscription_link}`\n\n"
        "👆🏻 برای کپی کردن لینک بالا فقط کافیست آدرس لینک را یک بار لمس کنید!"
    )
    await bot.send_photo(
        chat_id=user_id,
        photo=qr_image,
        caption=text,
        parse_mode="Markdown",
    )


# -------------------------
# وضعیت های خرید
# -------------------------

class PurchaseStates(StatesGroup):
    waiting_quantity = State()
    waiting_username = State()
    waiting_payment = State()
    waiting_payment_proof = State()


# -------------------------
# صفحه محصولات
# -------------------------

@router.callback_query(F.data == "buy_vip")
async def buy_vip_handler(callback: CallbackQuery):
    await callback.answer()
    text = (
        "🌏 یکی از پنل ها رو انتخاب کنید 📌\n\n"
        "⭕️ پیشنهاد دکتر ویتوری اختصاصی ⭕️\n\n"
        "👑 پنل ویتوری اختصاصی ۵۰ سرور آیپی ثابت فول تانل هوشمند "
        "متصل در سخت‌ترین شرایط اینترنت 🇩🇪🇳🇱🇫🇷🇯🇵🇹🇷🇶🇦🇺🇸🇫🇮🇲🇽🇳🇿\n\n"
        "سرور گیم 🎮\n"
        "سرور حذف تبلیغات هوشمند 🎶📹\n"
        "سرور مخصوص هوش مصنوعی‌ها 📱\n\n"
        "📱 وایرگارد\n"
        "سرور گیم 🎮 | سرور وب 🌐\n"
        "سرعت عالی و پایدار، ریجستر خوب و پینگ پایین ✔️"
    )
    await callback.message.edit_text(
        text,
        reply_markup=await customer_subscription_keyboard()
    )


@router.callback_query(F.data == "telegram_proxy")
async def telegram_proxy_handler(callback: CallbackQuery):
    await callback.answer("🚧 این بخش به‌زودی فعال می‌شود.", show_alert=True)


@router.callback_query(F.data == "multi_location")
async def multi_location_handler(callback: CallbackQuery):
    await callback.answer()
    image_path = Path(__file__).resolve().parents[2] / "assets" / "images" / "multi_location.webp.png"
    if not image_path.is_file():
        await callback.answer("تصویر مولتی‌لوکیشن پیدا نشد.", show_alert=True)
        return
    await callback.message.delete()
    await callback.bot.send_photo(
        chat_id=callback.from_user.id,
        photo=FSInputFile(image_path),
        caption="⭕️ نامحدود تانل بیشتر ۲۰ سرور تخصصی سرعت عالی و پایدار 🚀\n\n⭕️ مصرف منصفانه ⭕️",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="نامحدود تانل 1 کاربر", callback_data="multi_tunnel_1")],
            [InlineKeyboardButton(text="نامحدود تانل 2 کاربر", callback_data="multi_tunnel_2")],
            [InlineKeyboardButton(text="نامحدود تانل 3 کاربر", callback_data="multi_tunnel_3")],
            [InlineKeyboardButton(text="🏠 بازگشت به لیست سرورها", callback_data="back_servers")],
        ])
    )


async def show_products(callback: CallbackQuery, service_type: str, title: str):
    async with AsyncSessionLocal() as session:
        result = await session.scalars(
            select(Product)
            .where(
                Product.service_type == service_type,
                Product.is_active.is_(True)
            )
            .order_by(Product.sort_order, Product.id)
        )
        products = result.all()

    await callback.answer()

    buttons = []
    if products:
        buttons.append([
            InlineKeyboardButton(text="📦 محصول", callback_data="ignore"),
            InlineKeyboardButton(text="💲 مبلغ", callback_data="ignore"),
        ])
    for product in products:
        buttons.append([
            InlineKeyboardButton(
                text=product.name,
                callback_data=f"product_{product.id}"
            ),
            InlineKeyboardButton(
                text=f"{product.price:,} تومان",
                callback_data=f"product_{product.id}"
            ),
        ])
    buttons.append([
        InlineKeyboardButton(text="🔙 بازگشت به انتخاب کاربران", callback_data="multi_location")
    ])
    if not products:
        title += "\n\n📦 در حال حاضر محصول فعالی برای این پلن ثبت نشده است."

    await callback.message.delete()
    await callback.bot.send_message(
        chat_id=callback.from_user.id,
        text=title,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons)
    )


@router.callback_query(F.data.in_({"multi_tunnel_1", "multi_tunnel_2", "multi_tunnel_3"}))
async def multi_tunnel_select_handler(callback: CallbackQuery):
    users_count = callback.data.split("_")[-1]
    users = {
        "multi_tunnel_1": "۱ کاربر",
        "multi_tunnel_2": "۲ کاربر",
        "multi_tunnel_3": "۳ کاربر",
    }
    await show_products(
        callback,
        callback.data,
        f"💎 محصولات نامحدود تانل {users[callback.data]}\n\n"
        "لطفاً محصول مورد نظر را انتخاب کنید:"
    )


@router.callback_query(F.data == "back_servers")
async def back_servers_handler(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    await state.clear()
    await callback.message.delete()
    await show_servers_menu(callback.bot, callback.from_user.id)


def servers_text():
    return (
        "🌏 یکی از پنل ها رو انتخاب کنید 📌\n\n"
        "⭕️ پیشنهاد دکتر ویتوری اختصاصی ⭕️\n\n"
        "👑 پنل ویتوری اختصاصی ۵۰ سرور آیپی ثابت فول تانل "
        "هوشمند متصل در سخترین شرایط اینترنت "
        "🇩🇪🇳🇱🇫🇷🇯🇵🇹🇷🇶🇦🇺🇸🇫🇮🇲🇽🇳🇿\n\n"
        "سرور گیم 🎮 سرور حذف تبلیغات هوشمند 🎶📹 "
        "سرور مخصوص هوش مصنوعی ها 📱\n\n"
        "📱 وایرگاد سرور گیم 🎮 سرور وب 🌐 "
        "سرعت عالی و پایدار ریجستر خوب و پینگ پایین ✔️"
    )

async def customer_subscription_keyboard():
    async with AsyncSessionLocal() as session:
        categories = (await session.scalars(select(ProductCategory))).all()
    enabled = {category.code for category in categories if category.is_enabled}
    # اگر رکورد دسته هنوز ساخته نشده، آن دسته به‌صورت پیش‌فرض فعال است.
    if not categories:
        enabled = {"static_ip", "multi_location", "telegram_proxy"}
    from bot.keyboards.main import subscription_keyboard
    return subscription_keyboard(enabled)


async def show_servers_menu(bot, chat_id):
    await bot.send_message(
        chat_id=chat_id,
        text=servers_text(),
        reply_markup=await customer_subscription_keyboard()
    )


@router.callback_query(F.data == "back_main")
async def back_main_handler(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    await state.clear()
    user = callback.from_user
    try:
        await callback.message.delete()
    except Exception:
        pass
    await callback.bot.send_message(
        chat_id=user.id,
        text=f"💗 کاربر عزیز <b>{escape(user.full_name)}</b> خوش آمدید 👨🏻‍🚀\n\n"
        "💎 بهترین سرورها با اتصالی هوشمند مخصوص سخت‌ترین اختلال و قطعی‌ها\n"
        "مخصوص گیم و وب و کارهای حساس همراه با آی‌پی ثابت ⚡",
        reply_markup=main_keyboard(user.id in settings.admin_ids_list)
    )

@router.callback_query(F.data == "static_ip")
async def static_ip_handler(callback: CallbackQuery, state: FSMContext):
    await state.clear()

    async with AsyncSessionLocal() as session:
        result = await session.scalars(
            select(Product)
            .where(
                Product.service_type == "static_ip",
                Product.is_active.is_(True)
            )
            .order_by(Product.sort_order, Product.id)
        )

        products = result.all()

        product_data = [
            (p.id, p.name, p.price)
            for p in products
        ]

    try:
        await callback.message.delete()
    except Exception:
        pass

    buttons = [
        [
            InlineKeyboardButton(
                text="محصول 📦",
                callback_data="ignore"
            ),
            InlineKeyboardButton(
                text="مبلغ 💲",
                callback_data="ignore"
            )
        ]
    ]

    for product_id, name, price in product_data:
        buttons.append([
            InlineKeyboardButton(
                text=name,
                callback_data=f"product_{product_id}"
            ),
            InlineKeyboardButton(
                text=f"{price:,} تومان",
                callback_data=f"product_{product_id}"
            )
        ])

    buttons.append([
        InlineKeyboardButton(
            text="🏠 بازگشت به لیست سرورها",
            callback_data="back_servers"
        )
    ])
    image_path = (
        Path(__file__).resolve().parents[2]
        / "assets"
        / "images"
        / "multi_location.webp.png"
    )

    caption = (
        "💎 مولتی لوکیشن با ۵۰ سرور فعال 😎\n\n"
        "🇹🇷🇩🇪🇯🇵🇺🇸🇫🇮🇫🇷🇨🇦🇳🇱🇸🇪\n\n"
        "⭕️ بدون محدودیت کاربر و زمان، آی‌پی ثابت تخصصی، "
        "تانل هوشمند و سرور گیم ⭕️\n\n"
        "⚡️ پرسرعت‌ترین سرویس ایران 👑\n\n"
        "📌 لطفاً محصول مورد نظر را انتخاب کنید:"
    )
    if not product_data:
        caption = "📦 در حال حاضر محصول فعالی برای این بخش ثبت نشده است.\n\n" + caption

    if not image_path.is_file():
        await callback.bot.send_message(
            chat_id=callback.from_user.id,
            text=f"❌ فایل عکس پیدا نشد:\n{image_path}"
        )
        return

    await callback.bot.send_photo(
        chat_id=callback.from_user.id,
        photo=FSInputFile(image_path),
        caption=caption,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons)
    )


@router.callback_query(F.data == "ignore")
async def ignore_handler(callback: CallbackQuery):
    await callback.answer()


# -------------------------
# انتخاب محصول و تعداد
# -------------------------

@router.callback_query(F.data.startswith("product_"))
async def product_detail_handler(
    callback: CallbackQuery,
    state: FSMContext
):

    await callback.answer()

    try:
        product_id = int(callback.data.split("_", 1)[1])
    except (ValueError, IndexError):
        return

    async with AsyncSessionLocal() as session:
        product = await session.scalar(
            select(Product).where(
                Product.id == product_id,
                Product.is_active.is_(True)
            )
        )

        if product is None:
            await callback.message.answer(
                "❌ این محصول دیگر فعال نیست."
            )
            return

        data = {
            "product_id": product.id,
            "product_name": product.name,
            "price": product.price,
            "traffic": product.traffic_limit_gb,
            "description": product.description or "",
            "service_type": product.service_type,
        }

    await state.clear()
    await state.update_data(**data)
    await report_event(callback.bot, "purchases", "انتخاب محصول", **{"کاربر": callback.from_user.id, "محصول": product.name, "مبلغ": f"{product.price:,} تومان"})

    await state.set_state(
        PurchaseStates.waiting_quantity
    )

    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="1")],
            [KeyboardButton(text="🔙 بازگشت")]
        ],
        resize_keyboard=True
    )

    await callback.message.answer(
        f"💵 قیمت محصول انتخابی : {data['price']:,} تومان\n\n"
        "📌 لطفا تعداد مورد نظر برای خرید از این محصول را "
        "وارد کنید یا روی 1 بزنید :",
        reply_markup=keyboard
    )


# -------------------------
# دریافت تعداد
# -------------------------

@router.message(PurchaseStates.waiting_quantity)
async def quantity_handler(
    message: Message,
    state: FSMContext
):

    if message.text == "🔙 بازگشت":
        await state.clear()

        await message.answer(
            "🏠 به منوی اصلی بازگشتید.",
            reply_markup=ReplyKeyboardRemove()
        )
        return

    try:
        quantity = int(message.text)
    except (ValueError, TypeError):
        await message.answer(
            "❌ لطفاً تعداد را به صورت عدد وارد کنید."
        )
        return

    if quantity < 1 or quantity > 100:
        await message.answer(
            "❌ تعداد باید بین ۱ تا ۱۰۰ باشد."
        )
        return

    data = await state.get_data()

    total_price = data["price"] * quantity

    await state.update_data(
        quantity=quantity,
        total_price=total_price
    )

    await state.set_state(
        PurchaseStates.waiting_username
    )

    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="خودکار انتخاب کن")],
            [KeyboardButton(text="🏠 بازگشت به منوی اصلی")]
        ],
        resize_keyboard=True
    )

    await message.answer(
        "🛒 سرویس مورد نظر انتخاب شد ✅\n\n"
        "📌 لطفا یک نام کاربری با حروف لاتین "
        "به طول حداکثر ۲۰ کاراکتر وارد کنید 📱\n\n"
        "⚜️ یا از گزینه زیر (خودکار انتخاب کن) "
        "استفاده کنید 🟢",
        reply_markup=keyboard
    )


# -------------------------
# تولید نام کاربری خودکار
# -------------------------

def generate_username(message: Message):

    first_name = message.from_user.first_name or "User"

    # فقط حروف لاتین و اعداد
    clean_name = re.sub(
        r"[^a-zA-Z0-9]",
        "",
        first_name
    )

    if not clean_name:
        clean_name = "User"

    username = f"Nr1One_{random.randint(1000, 9999)}"

    return username[:20]


# -------------------------
# ثبت نام کاربری
# -------------------------

async def finish_username(
    message: Message,
    state: FSMContext,
    username: str
):

    data = await state.get_data()

    await state.update_data(
        username=username
    )

    await state.set_state(
        PurchaseStates.waiting_payment
    )

    total_price = data["total_price"]

    invoice_number = random.randint(10000, 99999)
    invoice = (
        f"🛒 سرویس مورد نظر انتخاب شد ✅\n\n"
        f"📌 نام کاربری: {escape(username)} 🟢\n\n"
        f"📌 پیش‌فاکتور شماره {invoice_number}\n"
        f"👤 نام کاربری: {escape(username)}\n"
        f"🌐 سرویس: {escape(str(data['product_name']))}\n"
        f"💾 حجم بسته: {data['traffic']} گیگابایت\n"
        f"🔢 تعداد: {data['quantity']}\n\n"
        f"💰 مبلغ قابل پرداخت: {total_price:,} تومان\n\n"
        "🟢 جهت پرداخت صورت حساب از طریق دکمه زیر اقدام به پرداخت کنید 📌"
    )

    await message.answer(
        f"✅ نام کاربری {escape(username)} برای سرویس انتخاب شد ! 🟢",
        reply_markup=ReplyKeyboardRemove()
    )

    keyboard = await payment_methods_keyboard()

    invoice_message = await message.answer(
        invoice,
        reply_markup=keyboard
    )
    await state.update_data(
        invoice_message_id=invoice_message.message_id,
        invoice_number=invoice_number,
    )


@router.message(PurchaseStates.waiting_username)
async def username_handler(
    message: Message,
    state: FSMContext
):

    if message.text == "🏠 بازگشت به منوی اصلی":
        await state.clear()
        await message.answer(
            "🏠 به منوی اصلی بازگشتید.",
            reply_markup=ReplyKeyboardRemove()
        )
        return

    if message.text == "خودکار انتخاب کن":
        username = generate_username(message)

        await finish_username(
            message,
            state,
            username
        )
        return

    username = (message.text or "").strip()

    if not re.fullmatch(r"[a-zA-Z0-9_]{1,20}", username):
        await message.answer(
            "❌ نام کاربری نامعتبر است.\n\n"
            "فقط حروف لاتین، اعداد و زیرخط مجاز است.\n"
            "حداکثر طول نام کاربری ۲۰ کاراکتر است."
        )
        return

    await finish_username(
        message,
        state,
        username
    )


# -------------------------
# انتخاب روش پرداخت
# -------------------------

@router.callback_query(F.data.startswith("select_payment_"))
async def select_payment_handler(callback: CallbackQuery, state: FSMContext):
    try:
        method_id = int(callback.data.rsplit("_", 1)[1])
    except (ValueError, IndexError):
        await callback.answer("روش پرداخت نامعتبر است.", show_alert=True)
        return

    async with AsyncSessionLocal() as session:
        method = await session.get(PaymentMethod, method_id)
        if method is None or not method.is_active:
            await callback.answer("این روش پرداخت در دسترس نیست.", show_alert=True)
            return
        title = method.title
        description = method.description or ""
        payment_info = method.payment_info

    await callback.answer()
    await callback.message.answer(
        f"💳 روش پرداخت: {title}\n\n"
        f"{description}\n\n"
        f"📌 اطلاعات پرداخت:\n{payment_info}"
    )
    await state.update_data(payment_method_id=method_id, payment_method_title=title)
    await state.set_state(PurchaseStates.waiting_payment_proof)

@router.callback_query(F.data.in_({"pay_crypto", "pay_online", "pay_card"}))
async def payment_callback_handler(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    if not data.get("product_id"):
        await callback.answer("اطلاعات سفارش پیدا نشد.", show_alert=True)
        return

    if callback.data == "pay_card":
        await state.set_state(PurchaseStates.waiting_payment_proof)
        await callback.answer()
        await callback.message.answer(
            "💳 اطلاعات پرداخت کارت‌به‌کارت\n\n"
            "شماره کارت: `0000-0000-0000-0000`\n"
            "به نام: نام صاحب حساب\n\n"
            "پس از واریز، تصویر رسید پرداخت را همین‌جا ارسال کنید.\n"
            "📌 بعد از ارسال رسید، منتظر تأیید بخش مالی بمانید.",
            parse_mode="Markdown",
        )
        return

    await callback.answer("این روش پرداخت هنوز به درگاه متصل نشده است.", show_alert=True)


@router.message(PurchaseStates.waiting_payment_proof, F.photo)
async def payment_proof_handler(message: Message, state: FSMContext):
    data = await state.get_data()
    await state.update_data(payment_proof_file_id=message.photo[-1].file_id)
    pending_payment_orders[message.from_user.id] = {
        **data,
        "chat_id": message.chat.id,
        "user_id": message.from_user.id,
        "full_name": message.from_user.full_name or "—",
        "telegram_username": message.from_user.username or "—",
        "proof_file_id": message.photo[-1].file_id,
    }

    await message.answer(
        "✅ تصویر رسید دریافت شد.\n\n"
        "⏳ لطفاً منتظر تأیید بخش مالی بمانید.\n"
        "پس از تأیید پرداخت، اشتراک و QR Code اختصاصی برای شما ارسال می‌شود."
    )
    await report_event(message.bot, "payments", "رسید پرداخت دریافت شد", **{"کاربر": message.from_user.id, "مبلغ": f"{data.get('total_price', 0):,} تومان", "فاکتور": data.get('invoice_number', '-')})

    admin_caption = (
        "🧾 رسید پرداخت جدید\n"
        f"💬 Chat ID: {message.chat.id if message.chat else '—'}\n"
        f"🆔 User ID: {message.from_user.id if message.from_user else '—'}\n"
        f"👤 نام: {escape(message.from_user.full_name or '—')}\n"
        f"🔗 Username: @{message.from_user.username or '—'}\n"
        f"📌 نام کاربری سرویس: {escape(str(data.get('username', '-')))}\n"
        f"📦 محصول: {escape(str(data.get('product_name', '-')))}\n"
        f"💰 مبلغ: {data.get('total_price', 0):,} تومان\n"
        f"🧾 فاکتور: {data.get('invoice_number', '-')}"
    )
    admin_keyboard = InlineKeyboardMarkup(
        inline_keyboard=[[
            InlineKeyboardButton(
                text="✅ تأیید پرداخت",
                callback_data=f"admin_payment_approve:{message.from_user.id}"
            ),
            InlineKeyboardButton(
                text="❌ رد پرداخت",
                callback_data=f"admin_payment_reject:{message.from_user.id}"
            ),
        ]]
    )
    for admin_id in settings.admin_ids_list:
        await message.bot.send_photo(
            chat_id=admin_id,
            photo=message.photo[-1].file_id,
            caption=admin_caption,
            reply_markup=admin_keyboard,
        )


@router.callback_query(F.data.startswith("admin_payment_"))
async def admin_payment_review_handler(callback: CallbackQuery):
    if callback.from_user.id not in settings.admin_ids_list:
        await callback.answer("شما اجازه بررسی پرداخت را ندارید.", show_alert=True)
        return

    action, user_id_text = callback.data.rsplit(":", 1)
    user_id = int(user_id_text)
    order = pending_payment_orders.get(user_id)
    if order is None:
        await callback.answer("اطلاعات این رسید دیگر در حافظه ربات نیست.", show_alert=True)
        return

    if action == "admin_payment_reject":
        await callback.bot.send_message(
            chat_id=user_id,
            text=(
                "❌ پرداخت شما تأیید نشد.\n\n"
                "لطفاً اطلاعات پرداخت و تصویر رسید را بررسی کنید و در صورت نیاز دوباره ارسال کنید."
            )
        )
        await callback.answer("پرداخت رد شد.")
        await callback.message.edit_reply_markup(reply_markup=None)
        pending_payment_orders.pop(user_id, None)
        return

    await callback.bot.send_message(
        chat_id=user_id,
        text=(
            "✅ پرداخت شما تأیید شد.\n\n"
            "⏳ ساخت کانفیگ شما در حال انجام است و لینک اشتراک و QR Code پس از آماده‌شدن ارسال می‌شود."
        )
    )
    await callback.answer("پرداخت تأیید شد.")
    await callback.message.edit_reply_markup(reply_markup=None)
    pending_payment_orders.pop(user_id, None)


@router.message(PurchaseStates.waiting_payment_proof)
async def invalid_payment_proof_handler(message: Message):
    await message.answer("❌ لطفاً تصویر رسید پرداخت را ارسال کنید.")


@router.callback_query(F.data == "cancel_invoice_request")
async def cancel_invoice_callback(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    invoice_id = data.get("invoice_message_id")
    invoice_number = data.get("invoice_number", "-")
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[[
            InlineKeyboardButton(text="✅ بله، لغو شود", callback_data="cancel_invoice_yes"),
            InlineKeyboardButton(text="❌ خیر، ادامه خرید", callback_data="cancel_invoice_no"),
        ]]
    )
    await callback.answer()
    await callback.message.reply(
        f"📌 پیش‌فاکتور شماره {invoice_number}\n\n"
        "‼️ آیا از لغو پرداخت این فاکتور مطمئن هستید؟",
        reply_markup=keyboard,
    )

@router.message(
    PurchaseStates.waiting_payment,
    F.text.in_({
        "💵 پرداخت ارز دیجیتال",
        "💳 پرداخت آنلاین شاپرک",
        "📃 کارت به کارت اتوماتیک",
    })
)
async def payment_handler(
    message: Message,
    state: FSMContext
):

    payment_methods = {
        "💵 پرداخت ارز دیجیتال": "crypto",
        "💳 پرداخت آنلاین شاپرک": "online",
        "📃 کارت به کارت اتوماتیک": "card"
    }

    payment_type = payment_methods.get(message.text)

    if not payment_type:
        await message.answer(
            "لطفاً یکی از روش‌های پرداخت نمایش داده شده را انتخاب کنید."
        )
        return

    data = await state.get_data()

    await message.answer(
        "💳 روش پرداخت انتخاب شد.\n\n"
        f"👤 نام کاربری: {escape(data['username'])}\n"
        f"📦 محصول: {escape(str(data['product_name']))}\n"
        f"🔢 تعداد: {data['quantity']}\n"
        f"💰 مبلغ: {data['total_price']:,} تومان\n\n"
        "⚠️ در حال حاضر درگاه پرداخت واقعی متصل نشده است.\n"
        "این مرحله صرفاً برای تست جریان خرید است.",
        reply_markup=ReplyKeyboardRemove()
    )

    await state.clear()


@router.message(
    PurchaseStates.waiting_payment,
    F.text == "🔙 بازگشت"
)
async def cancel_invoice_reply_request(message: Message, state: FSMContext):
    data = await state.get_data()
    invoice_id = data.get("invoice_message_id")
    invoice_number = data.get("invoice_number", "-")

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[[
            InlineKeyboardButton(text="✅ بله، لغو شود", callback_data="cancel_invoice_yes"),
            InlineKeyboardButton(text="❌ خیر، ادامه خرید", callback_data="cancel_invoice_no"),
        ]]
    )
    await message.answer(
        f"📌 پیش‌فاکتور شماره {invoice_number}\n\n"
        "‼️ آیا از لغو پرداخت این فاکتور مطمئن هستید؟",
        reply_parameters=ReplyParameters(message_id=invoice_id) if invoice_id else None,
        reply_markup=keyboard,
    )


@router.callback_query(F.data == "cancel_invoice_no")
async def cancel_invoice_no(callback: CallbackQuery):
    await callback.answer("لغو فاکتور انجام نشد.")
    await callback.message.delete()


@router.callback_query(F.data == "cancel_invoice_yes")
async def cancel_invoice_yes(callback: CallbackQuery, state: FSMContext):
    await callback.answer("فاکتور لغو شد.")
    data = await state.get_data()
    invoice_id = data.get("invoice_message_id")

    await callback.message.delete()
    if invoice_id:
        try:
            await callback.bot.delete_message(
                chat_id=callback.from_user.id,
                message_id=invoice_id,
            )
        except Exception:
            pass

    await state.clear()
    user = callback.from_user
    welcome = (
        f"💗 کاربر عزیز <b>{escape(user.full_name)}</b> خوش آمدید 👨🏻‍🚀\n\n"
        "💎 بهترین سرورها با اتصالی هوشمند مخصوص سخت‌ترین اختلال و قطعی‌ها\n"
        "مخصوص گیم و وب و کارهای حساس همراه با آی‌پی ثابت ⚡"
    )
    await callback.bot.send_message(
        chat_id=user.id,
        text=welcome,
        reply_markup=main_keyboard(user.id in settings.admin_ids_list),
    )
