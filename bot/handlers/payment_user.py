from html import escape
from aiogram import Router, F
from aiogram.types import CallbackQuery
from backend.database import AsyncSessionLocal
from backend.models import PaymentMethod
from backend.services.payment_service import PAYMENT_PURPOSES, payment_details

router = Router()

@router.callback_query(F.data.startswith("payselect:"))
async def select_payment_method(callback: CallbackQuery):
    try:
        _, method_id, purpose, reference_id = callback.data.split(":")
        method_id, reference_id = int(method_id), int(reference_id)
    except (ValueError, AttributeError):
        await callback.answer("درخواست نامعتبر است.", show_alert=True); return
    if purpose not in PAYMENT_PURPOSES or reference_id <= 0:
        await callback.answer("درخواست پرداخت نامعتبر است.", show_alert=True); return
    async with AsyncSessionLocal() as session:
        method = await session.get(PaymentMethod, method_id)
    if method is None or not method.is_active:
        await callback.answer("این روش پرداخت دیگر فعال نیست.", show_alert=True); return
    details = payment_details(method)
    detail_text = "\n".join(f"{escape(str(k))}: {escape(str(v))}" for k, v in details.items())
    if not detail_text:
        detail_text = escape(method.payment_info or "اطلاعاتی ثبت نشده است.")
    await callback.message.edit_text(f"💳 <b>{escape(method.title)}</b>\n\n{escape(method.description or '')}\n\n{detail_text}\n\n📌 شناسه پرداخت: <code>{reference_id}</code>")
    await callback.answer()
