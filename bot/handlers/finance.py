from aiogram import Router, F
import re
from aiogram.types import CallbackQuery, Message, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from sqlalchemy import select
from backend.database import AsyncSessionLocal
from backend.models import User, WalletTransaction, GiftCode
from backend.models import WalletDeposit
from datetime import datetime, timedelta, timezone
from backend.config import settings
from bot.keyboards.finance import finance_keyboard
from bot.services.reporting import report_event

router = Router()
class FinanceStates(StatesGroup):
    balance_user = State(); balance_amount = State(); gift_code = State(); gift_amount = State(); gift_expiry = State()
    report_date = State()

def is_admin(user_id: int) -> bool:
    return user_id in settings.admin_ids_list

@router.callback_query(F.data == "finance_admin")
async def finance_admin_handler(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ دسترسی غیرمجاز", show_alert=True); return
    await callback.message.edit_text("💰 <b>امور مالی NR TEAM</b>\n\nامور مالی ربات را مدیریت کنید.", reply_markup=finance_keyboard())
    await callback.answer()

@router.callback_query(F.data.in_({"finance_add_balance", "finance_deposits", "finance_transactions", "finance_settings"}))
async def finance_placeholder(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ دسترسی غیرمجاز", show_alert=True); return
    labels = {"finance_add_balance": "➕ افزایش موجودی کاربران", "finance_deposits": "📥 درخواست‌های واریز", "finance_transactions": "📊 گزارش تراکنش‌ها", "finance_gifts": "🎁 مدیریت کدهای هدیه", "finance_settings": "⚙️ تنظیمات مالی"}
    if callback.data == "finance_add_balance":
        await state.set_state(FinanceStates.balance_user)
        await callback.message.edit_text("➕ برای شارژ یا کسر، Chat ID کاربر را ارسال کنید:\nمثال: 123456789")
        return
    if callback.data == "finance_transactions":
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="📅 امروز", callback_data="report:day")],
            [InlineKeyboardButton(text="📆 ۷ روز اخیر", callback_data="report:week")],
            [InlineKeyboardButton(text="🗓 ۳۰ روز اخیر", callback_data="report:month")],
            [InlineKeyboardButton(text="🔎 جستجو بر اساس تاریخ", callback_data="report:custom")],
            [InlineKeyboardButton(text="🔙 بازگشت", callback_data="finance_admin")],
        ])
        await callback.message.edit_text("📊 گزارش تراکنش‌ها\n\nبازه گزارش را انتخاب کنید:", reply_markup=keyboard)
        await callback.answer(); return
    if callback.data == "finance_deposits":
        async with AsyncSessionLocal() as session:
            deposits = (await session.scalars(select(WalletDeposit).where(WalletDeposit.status == "pending").order_by(WalletDeposit.id.desc()))).all()
        rows = [[InlineKeyboardButton(text=f"📥 درخواست #{d.id} | {d.amount:,} تومان", callback_data=f"deposit:view:{d.id}")] for d in deposits]
        rows.append([InlineKeyboardButton(text="🔙 بازگشت", callback_data="finance_admin")])
        await callback.message.edit_text("📥 درخواست‌های واریز" if deposits else "درخواست واریز در انتظاری وجود ندارد.", reply_markup=InlineKeyboardMarkup(inline_keyboard=rows)); await callback.answer(); return
    if callback.data == "finance_gifts":
        keyboard=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="➕ ساخت کد هدیه", callback_data="gift_create")],[InlineKeyboardButton(text="📋 فهرست کدها", callback_data="gift_list")],[InlineKeyboardButton(text="🔙 بازگشت", callback_data="finance_admin")]])
        await callback.message.edit_text("🎁 مدیریت کدهای هدیه", reply_markup=keyboard); await callback.answer(); return
    await callback.message.edit_text(f"<b>{labels[callback.data]}</b>\n\nاین بخش در مرحله بعد تکمیل می‌شود.", reply_markup=finance_keyboard())
    await callback.answer()

def report_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🔙 بازگشت به امور مالی", callback_data="finance_admin")]])

async def render_report(message, start, end):
    async with AsyncSessionLocal() as session:
        transactions = (await session.scalars(select(WalletTransaction).where(WalletTransaction.created_at >= start, WalletTransaction.created_at < end).order_by(WalletTransaction.created_at.desc()))).all()
        deposits = (await session.scalars(select(WalletDeposit).where(WalletDeposit.created_at >= start, WalletDeposit.created_at < end))).all()
    credit = sum(max(t.amount, 0) for t in transactions); debit = sum(abs(min(t.amount, 0)) for t in transactions)
    lines = ["📊 <b>گزارش مالی NR TEAM</b>", f"📅 از {start.strftime('%Y-%m-%d')} تا {end.strftime('%Y-%m-%d')}", "", f"🔢 تعداد تراکنش‌ها: {len(transactions)}", f"🟢 مجموع ورودی: {credit:,} تومان", f"🔴 مجموع خروجی: {debit:,} تومان", f"📥 درخواست‌های واریز: {len(deposits)}"]
    for t in transactions[:30]:
        lines.append(f"• {t.created_at.strftime('%m-%d %H:%M')} | {t.transaction_type} | {t.amount:,} تومان | کاربر {t.user_id}")
    await message.edit_text("\n".join(lines), reply_markup=report_keyboard())

@router.callback_query(F.data.in_({"report:day", "report:week", "report:month"}))
async def quick_report(callback: CallbackQuery):
    if not is_admin(callback.from_user.id): return
    now=datetime.now(timezone.utc); days={"report:day":1,"report:week":7,"report:month":30}[callback.data]
    await render_report(callback.message, now-timedelta(days=days), now); await callback.answer()

@router.callback_query(F.data == "report:custom")
async def custom_report_start(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id): return
    await state.set_state(FinanceStates.report_date); await callback.message.edit_text("🔎 تاریخ شروع و پایان را به شکل زیر ارسال کنید:\nYYYY-MM-DD YYYY-MM-DD"); await callback.answer()

@router.message(FinanceStates.report_date)
async def custom_report(message: Message, state: FSMContext):
    try:
        first,last=(message.text or '').split()
        start=datetime.strptime(first,'%Y-%m-%d').replace(tzinfo=timezone.utc)
        end=datetime.strptime(last,'%Y-%m-%d').replace(tzinfo=timezone.utc)+timedelta(days=1)
    except (ValueError, TypeError):
        await message.answer("❌ فرمت صحیح: 2026-01-01 2026-01-31"); return
    await state.clear(); await render_report(message, start, end)

@router.message(FinanceStates.balance_user, F.text.regexp(r"^\d+$"))
async def finance_chat_id(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id): return
    # فقط زمانی این ورودی را بپذیر که مدیر از بخش شارژ وارد شده باشد.
    await state.update_data(target_chat_id=int(message.text)); await state.set_state(FinanceStates.balance_amount)
    await message.answer("مبلغ را با علامت وارد کنید؛ مثبت برای شارژ و منفی برای کسر.\nمثال: +50000 یا -20000")

@router.message(FinanceStates.balance_amount)
async def finance_balance_apply(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id): await state.clear(); return
    try: amount = int((message.text or '').replace(',', '').strip())
    except ValueError: await message.answer("❌ مبلغ نامعتبر است."); return
    if amount == 0: await message.answer("❌ مبلغ نمی‌تواند صفر باشد."); return
    data = await state.get_data()
    async with AsyncSessionLocal() as session:
        user = await session.scalar(select(User).where(User.telegram_id == data['target_chat_id']))
        if not user: await state.clear(); await message.answer("❌ کاربر پیدا نشد."); return
        if amount < 0 and (user.balance or 0) < abs(amount): await message.answer("❌ موجودی کاربر کافی نیست."); return
        user.balance = (user.balance or 0) + amount
        session.add(WalletTransaction(user_id=user.id, amount=amount, transaction_type='admin_credit' if amount > 0 else 'admin_debit', description=f'تغییر دستی توسط مدیر {message.from_user.id}'))
        await session.commit(); balance = user.balance
    await state.clear(); await message.answer(f"✅ انجام شد. موجودی جدید: {balance:,} تومان")
    await report_event(message.bot, "wallet", "تغییر موجودی دستی", **{"Chat ID": data['target_chat_id'], "مبلغ": f"{amount:,} تومان", "موجودی جدید": f"{balance:,} تومان", "مدیر": message.from_user.id})
    await message.bot.send_message(data['target_chat_id'], f"{'✅ شارژ' if amount > 0 else '➖ کسر'} موجودی\nمبلغ: {abs(amount):,} تومان\nموجودی جدید: {balance:,} تومان")

@router.callback_query(F.data == "finance_gifts")
async def gift_start(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id): return
    await state.set_state(FinanceStates.gift_code); await callback.message.edit_text("🎁 کد هدیه را وارد کنید:"); await callback.answer()

@router.message(FinanceStates.gift_code)
async def gift_code(message: Message, state: FSMContext):
    code=(message.text or '').strip().upper()
    if not re.fullmatch(r"[A-Z0-9]{6}", code):
        await message.answer("❌ کد باید دقیقاً ۶ کاراکتر انگلیسی یا عددی باشد. مثال: NR1A25"); return
    async with AsyncSessionLocal() as session:
        exists=await session.scalar(select(GiftCode).where(GiftCode.code == code))
    if exists:
        await message.answer("❌ این کد قبلاً ثبت شده است."); return
    await state.update_data(code=code); await state.set_state(FinanceStates.gift_amount); await message.answer("مبلغ اعتبار کد را به تومان وارد کنید:")

@router.message(FinanceStates.gift_amount)
async def gift_amount(message: Message, state: FSMContext):
    try: amount=int((message.text or '').replace(',','')); assert amount>0
    except (ValueError, AssertionError): await message.answer("❌ مبلغ نامعتبر است."); return
    await state.update_data(amount=amount); await state.set_state(FinanceStates.gift_expiry); await message.answer("تاریخ انقضا را به‌صورت YYYY-MM-DD وارد کنید یا - برای بدون انقضا:")

@router.message(FinanceStates.gift_expiry)
async def gift_save(message: Message, state: FSMContext):
    from datetime import datetime, timezone
    data=await state.get_data(); value=(message.text or '').strip(); expires=None
    if value != '-':
        try: expires=datetime.strptime(value, '%Y-%m-%d').replace(tzinfo=timezone.utc)
        except ValueError: await message.answer('❌ فرمت تاریخ صحیح نیست.'); return
    async with AsyncSessionLocal() as session:
        exists=await session.scalar(select(GiftCode).where(GiftCode.code == data['code']))
        if exists:
            await state.clear(); await message.answer('❌ این کد قبلاً ثبت شده است.'); return
        session.add(GiftCode(code=data['code'], amount=data['amount'], expires_at=expires, is_active=True, max_uses=1, used_count=0)); await session.commit()
    await state.clear(); await message.answer('✅ کد هدیه ثبت شد.', reply_markup=finance_keyboard())
    await report_event(message.bot, "wallet", "کد هدیه ساخته شد", **{"کد": data['code'], "مبلغ": f"{data['amount']:,} تومان", "مدیر": message.from_user.id})

@router.callback_query(F.data.startswith("deposit:view:"))
async def deposit_view(callback: CallbackQuery):
    if not is_admin(callback.from_user.id): return
    did=int(callback.data.rsplit(':',1)[1])
    async with AsyncSessionLocal() as session:
        deposit=await session.get(WalletDeposit,did); user=await session.get(User,deposit.user_id) if deposit else None
    if not deposit: await callback.answer('درخواست پیدا نشد.',show_alert=True); return
    kb=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text='✅ تأیید',callback_data=f'deposit:approve:{did}'),InlineKeyboardButton(text='❌ رد',callback_data=f'deposit:reject:{did}')],[InlineKeyboardButton(text='🔙 بازگشت',callback_data='finance_deposits')]])
    await callback.message.edit_text(f'📥 درخواست واریز #{did}\n👤 کاربر: {user.telegram_id if user else "-"}\n💰 مبلغ: {deposit.amount:,} تومان\n🧾 فیش: {deposit.proof_file_id or "ارسال نشده"}',reply_markup=kb); await callback.answer()

@router.callback_query(F.data.startswith("deposit:"))
async def deposit_decision(callback: CallbackQuery):
    if not is_admin(callback.from_user.id): return
    action,did=callback.data.split(':')[1:]; did=int(did)
    async with AsyncSessionLocal() as session:
        deposit=await session.get(WalletDeposit,did)
        if not deposit or deposit.status != 'pending': await callback.answer('این درخواست قبلاً بررسی شده.',show_alert=True); return
        user=await session.get(User,deposit.user_id); deposit.status='approved' if action=='approve' else 'rejected'
        if action=='approve':
            user.balance=(user.balance or 0)+deposit.amount
            session.add(WalletTransaction(user_id=user.id,amount=deposit.amount,transaction_type='deposit_credit',reference_id=str(deposit.id),description='تأیید واریز توسط مدیر'))
        await session.commit()
    await callback.bot.send_message(user.telegram_id, f"{'✅ واریز شما تأیید شد' if action=='approve' else '❌ واریز شما رد شد'}\n💰 مبلغ: {deposit.amount:,} تومان")
    await report_event(callback.bot, "payments", "بررسی درخواست واریز", **{"درخواست": did, "کاربر": user.telegram_id, "مبلغ": f"{deposit.amount:,} تومان", "نتیجه": "تأیید" if action == "approve" else "رد", "مدیر": callback.from_user.id})
    await callback.answer('عملیات انجام شد.'); await callback.message.edit_text('✅ درخواست بررسی شد.',reply_markup=finance_keyboard())

@router.callback_query(F.data == "gift_create")
async def gift_create(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ دسترسی ندارید.", show_alert=True)
        return
    await state.set_state(FinanceStates.gift_code); await callback.message.edit_text('🎁 کد هدیه را وارد کنید:'); await callback.answer()

@router.callback_query(F.data == "gift_list")
async def gift_list(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ دسترسی ندارید.", show_alert=True)
        return
    async with AsyncSessionLocal() as session: gifts=(await session.scalars(select(GiftCode).order_by(GiftCode.id.desc()))).all()
    text='🎁 کدهای هدیه\n\n'+('\n'.join(f'{g.code} | {g.amount:,} تومان | استفاده: {g.used_count}/{g.max_uses} | {"فعال" if g.is_active else "غیرفعال"}' for g in gifts) if gifts else 'کدی ثبت نشده است.')
    await callback.message.edit_text(text,reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text='🔙 بازگشت',callback_data='finance_gifts')]])); await callback.answer()

