import json
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from sqlalchemy import select
from backend.models import PaymentMethod
from backend.models import User, WalletDeposit, RenewalOrder, Subscription

PAYMENT_PURPOSES = {"purchase": "خرید اشتراک", "renew": "تمدید اشتراک", "wallet": "افزایش موجودی کیف پول"}

async def get_active_payment_methods(session):
    result = await session.scalars(select(PaymentMethod).where(PaymentMethod.is_active.is_(True)).order_by(PaymentMethod.sort_order, PaymentMethod.id))
    return result.all()

def payment_methods_keyboard(methods, purpose: str, reference_id: int):
    if purpose not in PAYMENT_PURPOSES or reference_id <= 0:
        raise ValueError("Invalid payment request")
    rows = [[InlineKeyboardButton(text=f"💳 {method.title}", callback_data=f"payselect:{method.id}:{purpose}:{reference_id}")] for method in methods]
    rows.append([InlineKeyboardButton(text="🔙 بازگشت", callback_data="back_main")])
    return InlineKeyboardMarkup(inline_keyboard=rows)

def payment_details(method):
    try:
        return json.loads(method.config or "{}")
    except (TypeError, ValueError):
        return {}

async def show_payment_methods(message, purpose: str, reference_id: int):
    if purpose not in PAYMENT_PURPOSES or reference_id <= 0:
        raise ValueError("Invalid payment request")
    from backend.database import AsyncSessionLocal
    async with AsyncSessionLocal() as session:
        methods = await get_active_payment_methods(session)
    if not methods:
        await message.answer("⚠️ در حال حاضر هیچ روش پرداخت فعالی وجود ندارد.\nلطفاً با پشتیبانی تماس بگیرید.")
        return
    await message.answer(f"💳 <b>انتخاب روش پرداخت</b>\n\nمورد پرداخت: {PAYMENT_PURPOSES[purpose]}\n\nروش موردنظر را انتخاب کنید:", reply_markup=payment_methods_keyboard(methods, purpose, reference_id))

async def create_wallet_deposit(session, telegram_id: int, amount: int):
    if amount <= 0:
        raise ValueError("مبلغ نامعتبر است.")
    user = await session.scalar(select(User).where(User.telegram_id == telegram_id))
    if user is None:
        raise ValueError("کاربر پیدا نشد.")
    deposit = WalletDeposit(user_id=user.id, amount=amount)
    session.add(deposit)
    await session.flush()
    return deposit

async def create_renewal_order(session, telegram_id: int, subscription_id: int):
    user = await session.scalar(select(User).where(User.telegram_id == telegram_id))
    subscription = await session.scalar(select(Subscription).where(Subscription.id == subscription_id, Subscription.user_id == user.id if user else False))
    if user is None or subscription is None:
        raise ValueError("سرویس پیدا نشد.")
    if not subscription.price or subscription.price <= 0:
        raise ValueError("قیمت تمدید این سرویس ثبت نشده است.")
    order = RenewalOrder(user_id=user.id, subscription_id=subscription.id, amount=subscription.price)
    session.add(order)
    await session.flush()
    return order
