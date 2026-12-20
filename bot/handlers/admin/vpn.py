from aiogram import Router, F
from aiogram.types import CallbackQuery, Message, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from sqlalchemy import select
from backend.config import is_admin
from backend.database import AsyncSessionLocal
from backend.models import VpnPanel
from backend.services.version_checker import is_supported_version
from backend.security import encrypt_password
from bot.services.reporting import backup_panel_config

router = Router()

class VpnPanelStates(StatesGroup):
    name = State()
    url = State()
    username = State()
    password = State()
    version = State()

class VpnPanelEditStates(StatesGroup):
    name = State()
    url = State()
    username = State()
    password = State()
    version = State()

def vpn_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➕ ثبت پنل جدید", callback_data="admin:vpn:add")],
        [InlineKeyboardButton(text="📋 مشاهده پنل‌ها", callback_data="admin:vpn:list")],
        [InlineKeyboardButton(text="🔙 بازگشت", callback_data="admin:home")],
    ])

@router.callback_query(F.data == "admin:vpn")
async def vpn_menu(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ دسترسی ندارید.", show_alert=True); return
    await callback.message.edit_text("🖥 تنظیم پنل VPN\n\nپنل‌های ثبت‌شده را مدیریت کنید:", reply_markup=vpn_keyboard())
    await callback.answer()

@router.callback_query(F.data == "admin:vpn:add")
async def vpn_add_start(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id): return
    await state.set_state(VpnPanelStates.name)
    await callback.message.answer("نام پنل را وارد کنید:")
    await callback.answer()

@router.message(VpnPanelStates.name)
async def vpn_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text.strip())
    await state.set_state(VpnPanelStates.url)
    await message.answer("آدرس کامل پنل را وارد کنید، مثال: https://panel.example.com:2053")

@router.message(VpnPanelStates.url)
async def vpn_url(message: Message, state: FSMContext):
    value = (message.text or "").strip()
    if not value.startswith(("http://", "https://")):
        await message.answer("❌ آدرس باید با http:// یا https:// شروع شود."); return
    await state.update_data(url=value)
    await state.set_state(VpnPanelStates.username)
    await message.answer("نام کاربری پنل را وارد کنید:")

@router.message(VpnPanelStates.username)
async def vpn_username(message: Message, state: FSMContext):
    await state.update_data(username=(message.text or "").strip())
    await state.set_state(VpnPanelStates.password)
    await message.answer("رمز عبور پنل را وارد کنید:")

@router.message(VpnPanelStates.password)
async def vpn_password(message: Message, state: FSMContext):
    try:
        encrypted_password = encrypt_password((message.text or "").strip())
    except RuntimeError as exc:
        await message.answer(f"❌ {exc}")
        return
    await state.update_data(password=encrypted_password)
    await state.set_state(VpnPanelStates.version)
    await message.answer("نسخه Sanaei را وارد کنید (حداقل 3.0.0)، مثال: 3.1.0")

@router.message(VpnPanelStates.version)
async def vpn_version(message: Message, state: FSMContext):
    version = (message.text or "").strip()
    if not is_supported_version(version):
        await message.answer("❌ فقط نسخه Sanaei 3.0.0 یا بالاتر قابل قبول است.")
        return
    await state.update_data(version=version.lstrip("vV"))
    data = await state.get_data()
    async with AsyncSessionLocal() as session:
        session.add(VpnPanel(name=data["name"], panel_url=data["url"], username=data["username"], password=data["password"], version=data["version"], is_connected=False))
        await session.commit()
    await state.clear()
    await message.answer("✅ پنل ذخیره شد. وضعیت اتصال تا زمان تست واقعی: تأیید نشده.", reply_markup=vpn_keyboard())
    # گزارش بدون رمز عبور؛ رمز پنل هرگز در تاپیک گزارش ارسال نمی‌شود.
    async with AsyncSessionLocal() as session:
        saved = await session.scalar(select(VpnPanel).order_by(VpnPanel.id.desc()))
    await backup_panel_config(message.bot, saved)

@router.callback_query(F.data == "admin:vpn:list")
async def vpn_list(callback: CallbackQuery):
    async with AsyncSessionLocal() as session:
        panels = (await session.scalars(select(VpnPanel).order_by(VpnPanel.id.desc()))).all()
    text = "📋 پنل‌های ثبت‌شده\n\n" + ("\n".join(f"{'🟢' if p.is_enabled else '🔴'} {p.name} | {'فعال' if p.is_enabled else 'خاموش'} | اتصال: {'🟢' if p.is_connected else '🔴'}" for p in panels) if panels else "پنلی ثبت نشده است.")
    rows = []
    for p in panels:
        rows.append([InlineKeyboardButton(text=f"🖥 {p.name}", callback_data=f"admin:vpn:view:{p.id}")])
    rows.append([InlineKeyboardButton(text="🔙 بازگشت", callback_data="admin:vpn")])
    await callback.message.edit_text(text, reply_markup=InlineKeyboardMarkup(inline_keyboard=rows))
    await callback.answer()


@router.callback_query(F.data.startswith("admin:vpn:view:"))
async def vpn_view(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ دسترسی ندارید.", show_alert=True)
        return
    panel_id = int(callback.data.rsplit(":", 1)[1])
    async with AsyncSessionLocal() as session:
        panel = await session.get(VpnPanel, panel_id)
    if panel is None:
        await callback.answer("پنل پیدا نشد.", show_alert=True)
        return
    status = "🟢 فعال" if panel.is_enabled else "🔴 خاموش"
    connection = "🟢 متصل" if panel.is_connected else "🔴 قطع"
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔄 تست اتصال", callback_data=f"admin:vpn:test:{panel.id}")],
        [InlineKeyboardButton(text="✏️ ویرایش", callback_data=f"admin:vpn:edit:{panel.id}")],
        [InlineKeyboardButton(text="🔴 خاموش کردن" if panel.is_enabled else "🟢 فعال کردن", callback_data=f"admin:vpn:toggle:{panel.id}")],
        [InlineKeyboardButton(text="🗑 حذف پنل", callback_data=f"admin:vpn:delete:{panel.id}")],
        [InlineKeyboardButton(text="🔙 بازگشت", callback_data="admin:vpn:list")],
    ])
    await callback.message.edit_text(
        f"🖥 <b>{panel.name}</b>\n\n🌐 آدرس: {panel.panel_url}\n"
        f"📦 نسخه: {panel.version or 'نامشخص'}\n⚙️ وضعیت: {status}\n🔌 اتصال: {connection}",
        reply_markup=keyboard,
    )
    await callback.answer()


@router.callback_query(F.data.startswith("admin:vpn:test:"))
async def vpn_test(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ دسترسی ندارید.", show_alert=True)
        return
    panel_id = int(callback.data.rsplit(":", 1)[1])
    async with AsyncSessionLocal() as session:
        panel = await session.get(VpnPanel, panel_id)
        if panel is None:
            await callback.answer("پنل پیدا نشد.", show_alert=True)
            return
        try:
            client = XUIClient(panel.panel_url, panel.username, decrypt_password(panel.password))
            await client.connect()
            await client.get_inbounds()
            await client.close()
            panel.is_connected = True
            await session.commit()
        except Exception as exc:
            panel.is_connected = False
            await session.commit()
            await callback.answer(f"❌ اتصال ناموفق: {str(exc)[:180]}", show_alert=True)
            return
    await callback.answer("✅ اتصال پنل موفق بود.", show_alert=True)
    callback.data = f"admin:vpn:view:{panel_id}"
    await vpn_view(callback)


@router.callback_query(F.data.startswith("admin:vpn:toggle:"))
async def vpn_toggle(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ دسترسی ندارید.", show_alert=True)
        return
    panel_id = int(callback.data.rsplit(":", 1)[1])
    async with AsyncSessionLocal() as session:
        panel = await session.get(VpnPanel, panel_id)
        if panel is None:
            await callback.answer("پنل پیدا نشد.", show_alert=True)
            return
        panel.is_enabled = not panel.is_enabled
        await session.commit()
    callback.data = f"admin:vpn:view:{panel_id}"
    await vpn_view(callback)


@router.callback_query(F.data.startswith("admin:vpn:delete:"))
async def vpn_delete_request(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ دسترسی ندارید.", show_alert=True)
        return
    panel_id = int(callback.data.rsplit(":", 1)[1])
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ بله، حذف شود", callback_data=f"admin:vpn:delete_confirm:{panel_id}")],
        [InlineKeyboardButton(text="❌ انصراف", callback_data=f"admin:vpn:view:{panel_id}")],
    ])
    await callback.message.edit_text("⚠️ حذف پنل فقط اطلاعات اتصال را حذف می‌کند. ادامه می‌دهید؟", reply_markup=keyboard)
    await callback.answer()


@router.callback_query(F.data.startswith("admin:vpn:delete_confirm:"))
async def vpn_delete_confirm(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ دسترسی ندارید.", show_alert=True)
        return
    panel_id = int(callback.data.rsplit(":", 1)[1])
    async with AsyncSessionLocal() as session:
        panel = await session.get(VpnPanel, panel_id)
        if panel:
            await session.delete(panel)
            await session.commit()
    await callback.answer("پنل حذف شد.", show_alert=True)
    callback.data = "admin:vpn:list"
    await vpn_list(callback)

@router.callback_query(F.data.startswith("admin:vpn:edit:"))
async def vpn_edit_start(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ دسترسی ندارید.", show_alert=True); return
    panel_id = int(callback.data.rsplit(":", 1)[1])
    async with AsyncSessionLocal() as session:
        panel = await session.get(VpnPanel, panel_id)
    if panel is None:
        await callback.answer("پنل پیدا نشد.", show_alert=True); return
    await state.update_data(edit_panel_id=panel_id, old_name=panel.name, old_url=panel.panel_url, old_username=panel.username, old_password=panel.password, old_version=panel.version or "3.0.0")
    await state.set_state(VpnPanelEditStates.name)
    await callback.message.edit_text(f"✏️ ویرایش پنل {panel.name}\n\nنام جدید را وارد کنید؛ برای حفظ مقدار فعلی - بفرستید:")
    await callback.answer()

@router.message(VpnPanelEditStates.name)
async def vpn_edit_name(message: Message, state: FSMContext):
    value = (message.text or '').strip()
    await state.update_data(name=value)
    await state.set_state(VpnPanelEditStates.url)
    await message.answer("آدرس جدید پنل را وارد کنید؛ برای حفظ مقدار فعلی - بفرستید:")

@router.message(VpnPanelEditStates.url)
async def vpn_edit_url(message: Message, state: FSMContext):
    data = await state.get_data(); value=(message.text or '').strip()
    if value != '-' and not value.startswith(('http://','https://')):
        await message.answer('❌ آدرس باید با http:// یا https:// شروع شود.'); return
    await state.update_data(url=value); await state.set_state(VpnPanelEditStates.username)
    await message.answer('نام کاربری جدید را وارد کنید؛ برای حفظ مقدار فعلی - بفرستید:')

@router.message(VpnPanelEditStates.username)
async def vpn_edit_username(message: Message, state: FSMContext):
    await state.update_data(username=(message.text or '').strip()); await state.set_state(VpnPanelEditStates.password)
    await message.answer('رمز جدید را وارد کنید؛ برای حفظ رمز فعلی - بفرستید:')

@router.message(VpnPanelEditStates.password)
async def vpn_edit_password(message: Message, state: FSMContext):
    value=(message.text or '').strip(); data=await state.get_data()
    if value != '-':
        try: value=encrypt_password(value)
        except RuntimeError as exc: await message.answer(f'❌ {exc}'); return
    else: value=data['old_password']
    await state.update_data(password=value); await state.set_state(VpnPanelEditStates.version)
    await message.answer('نسخه جدید Sanaei را وارد کنید؛ برای حفظ مقدار فعلی - بفرستید:')

@router.message(VpnPanelEditStates.version)
async def vpn_edit_version(message: Message, state: FSMContext):
    data=await state.get_data(); value=(message.text or '').strip()
    value=data['old_version'] if value == '-' else value
    if not is_supported_version(value): await message.answer('❌ نسخه باید 3.0.0 یا بالاتر باشد.'); return
    async with AsyncSessionLocal() as session:
        panel=await session.get(VpnPanel,data['edit_panel_id'])
        if panel is None: await state.clear(); await message.answer('❌ پنل پیدا نشد.'); return
        panel.name = data['old_name'] if data.get('name') == '-' else data['name']
        panel.panel_url = data['old_url'] if data.get('url') == '-' else data['url']
        panel.username = data['old_username'] if data.get('username') == '-' else data['username']
        panel.password=data['password']; panel.version=value.lstrip('vV'); panel.is_connected=False
        await session.commit()
    await state.clear(); await message.answer('✅ اطلاعات پنل ویرایش شد. وضعیت اتصال نیازمند بررسی مجدد است.',reply_markup=vpn_keyboard())
