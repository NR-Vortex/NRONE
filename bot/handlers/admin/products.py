from aiogram import Router, F
from aiogram.types import CallbackQuery, Message, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from sqlalchemy import select
from backend.config import is_admin
from backend.database import AsyncSessionLocal
from backend.models import Product, ProductCategory, VpnPanel
from backend.security import decrypt_password
from backend.services.xui_client import XUIClient, XUIConnectionError
from bot.keyboards.admin_products import CATEGORIES, product_categories_keyboard, category_management_keyboard, product_list_keyboard

router = Router()

class ProductStates(StatesGroup):
    name = State(); traffic = State(); price = State(); max_users = State(); duration = State(); server = State(); inbound = State(); description = State(); confirm = State()

async def get_category(session, code):
    category = await session.scalar(select(ProductCategory).where(ProductCategory.code == code))
    if category is None:
        category = ProductCategory(code=code, title=CATEGORIES[code], is_enabled=True)
        session.add(category)
        await session.flush()
    return category

def allowed(callback):
    return is_admin(callback.from_user.id)

@router.callback_query(F.data == "admin:products")
async def products_categories(callback: CallbackQuery):
    if not allowed(callback):
        await callback.answer("⛔ دسترسی ندارید.", show_alert=True); return
    await callback.message.edit_text("📦 مدیریت محصولات NR TEAM\n\nدسته مورد نظر را انتخاب کنید:", reply_markup=product_categories_keyboard())
    await callback.answer()

@router.callback_query(F.data.startswith("admin:products:category:"))
async def open_product_category(callback: CallbackQuery):
    if not allowed(callback):
        await callback.answer("⛔ دسترسی ندارید.", show_alert=True); return
    code = callback.data.rsplit(":", 1)[1]
    if code not in CATEGORIES:
        await callback.answer("دسته نامعتبر است.", show_alert=True); return
    async with AsyncSessionLocal() as session:
        category = await get_category(session, code)
        await session.commit()
        enabled = category.is_enabled
    await callback.message.edit_text(f"{CATEGORIES[code]}\n\nوضعیت فروشگاه: {'🟢 روشن' if enabled else '🔴 خاموش'}\n\nعملیات مورد نظر را انتخاب کنید:", reply_markup=category_management_keyboard(code, enabled))
    await callback.answer()

@router.callback_query(F.data.startswith("admin:product:toggle:"))
async def toggle_product_category(callback: CallbackQuery):
    if not allowed(callback):
        await callback.answer("⛔ دسترسی ندارید.", show_alert=True); return
    code = callback.data.rsplit(":", 1)[1]
    async with AsyncSessionLocal() as session:
        category = await get_category(session, code)
        category.is_enabled = not category.is_enabled
        enabled = category.is_enabled
        await session.commit()
    await callback.answer("بخش روشن شد." if enabled else "بخش خاموش شد.", show_alert=True)
    await callback.message.edit_text(f"{CATEGORIES[code]}\n\nوضعیت فروشگاه: {'🟢 روشن' if enabled else '🔴 خاموش'}", reply_markup=category_management_keyboard(code, enabled))

@router.callback_query(F.data.startswith("admin:product:list:"))
async def list_category_products(callback: CallbackQuery):
    if not allowed(callback):
        await callback.answer("⛔ دسترسی ندارید.", show_alert=True); return
    code = callback.data.rsplit(":", 1)[1]
    async with AsyncSessionLocal() as session:
        products = (await session.scalars(select(Product).where(Product.service_type == code).order_by(Product.sort_order, Product.id))).all()
    if not products:
        await callback.message.edit_text("هنوز محصولی برای این دسته ثبت نشده است.", reply_markup=category_management_keyboard(code, True))
    else:
        await callback.message.edit_text(f"📋 محصولات {CATEGORIES[code]}\n\nتعداد: {len(products)}", reply_markup=product_list_keyboard(products, code))
    await callback.answer()

def product_manage_keyboard(product_id, active):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔴 غیرفعال کردن" if active else "🟢 فعال کردن", callback_data=f"admin:product:toggle_item:{product_id}")],
        [InlineKeyboardButton(text="✏️ ویرایش", callback_data=f"admin:product:edit:{product_id}")],
        [InlineKeyboardButton(text="🗑 حذف محصول", callback_data=f"admin:product:delete:{product_id}")],
        [InlineKeyboardButton(text="🔙 بازگشت به فهرست", callback_data="admin:products")],
    ])

@router.callback_query(F.data.startswith("admin:product:view:"))
async def product_view(callback: CallbackQuery):
    if not allowed(callback): return
    product_id = int(callback.data.rsplit(":", 1)[1])
    async with AsyncSessionLocal() as session:
        product = await session.get(Product, product_id)
        panel = await session.get(VpnPanel, product.server_id) if product and product.server_id else None
    if not product:
        await callback.answer("محصول پیدا نشد.", show_alert=True); return
    text = (f"📦 <b>{product.name}</b>\n\nنوع سرویس: {product.service_type}\nحجم: {product.traffic_limit_gb} گیگابایت\nقیمت: {product.price:,} تومان\nکاربران مجاز: {product.max_users}\nمدت اعتبار: {product.duration_days} روز\nپنل: {panel.name if panel else 'نامشخص'}\nوضعیت: {'🟢 فعال' if product.is_active else '🔴 غیرفعال'}\n\n{product.description or ''}")
    await callback.message.edit_text(text, reply_markup=product_manage_keyboard(product.id, product.is_active)); await callback.answer()

@router.callback_query(F.data.startswith("admin:product:toggle_item:"))
async def product_toggle_item(callback: CallbackQuery):
    if not allowed(callback): return
    product_id = int(callback.data.rsplit(":", 1)[1])
    async with AsyncSessionLocal() as session:
        product = await session.get(Product, product_id)
        if not product: await callback.answer("محصول پیدا نشد.", show_alert=True); return
        product.is_active = not product.is_active; active = product.is_active; await session.commit()
    await callback.answer("وضعیت محصول تغییر کرد."); await callback.message.edit_reply_markup(reply_markup=product_manage_keyboard(product_id, active))

@router.callback_query(F.data.startswith("admin:product:delete:"))
async def product_delete_request(callback: CallbackQuery):
    if not allowed(callback): return
    product_id = int(callback.data.rsplit(":", 1)[1])
    keyboard = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="✅ بله، حذف شود", callback_data=f"admin:product:delete_confirm:{product_id}")], [InlineKeyboardButton(text="❌ انصراف", callback_data=f"admin:product:view:{product_id}")]])
    await callback.message.edit_text("⚠️ آیا از حذف این محصول مطمئن هستید؟", reply_markup=keyboard); await callback.answer()

@router.callback_query(F.data.startswith("admin:product:delete_confirm:"))
async def product_delete_confirm(callback: CallbackQuery):
    if not allowed(callback): return
    product_id = int(callback.data.rsplit(":", 1)[1])
    async with AsyncSessionLocal() as session:
        product = await session.get(Product, product_id)
        if product: await session.delete(product); await session.commit()
    await callback.answer("محصول حذف شد."); await callback.message.edit_text("✅ محصول حذف شد.", reply_markup=product_categories_keyboard())

@router.callback_query(F.data.startswith("admin:product:edit:"))
async def product_edit_placeholder(callback: CallbackQuery):
    await callback.answer("فرم ویرایش در مرحله بعد تکمیل می‌شود.", show_alert=True)

@router.callback_query(F.data.startswith("admin:product:add:"))
async def add_product_start_fsm(callback: CallbackQuery, state: FSMContext):
    if not allowed(callback): return
    code = callback.data.rsplit(":", 1)[1]
    async with AsyncSessionLocal() as session:
        panels = (await session.scalars(select(VpnPanel).where(VpnPanel.is_active.is_(True), VpnPanel.is_connected.is_(True)))).all()
    if not panels:
        await callback.message.edit_text(
            "⚠️ امکان ساخت محصول وجود ندارد.\n\n"
            "ابتدا از بخش «🖥 تنظیم پنل VPN» یک پنل Sanaei را ثبت و تست اتصال کنید.\n"
            "بعد از سبز شدن وضعیت اتصال، دوباره به ساخت محصول برگردید.",
            reply_markup=category_management_keyboard(code, True),
        )
        await callback.answer("ابتدا یک پنل فعال و متصل ثبت کنید.", show_alert=True)
        return
    await state.clear(); await state.update_data(service_type=code, panel_ids=[p.id for p in panels]); await state.set_state(ProductStates.name)
    await callback.message.edit_text(f"➕ ساخت محصول {CATEGORIES[code]}\n\nنام محصول را وارد کنید:"); await callback.answer()

@router.message(ProductStates.name)
async def product_name(message: Message, state: FSMContext):
    value=(message.text or '').strip()
    if not value: await message.answer("نام محصول نمی‌تواند خالی باشد."); return
    await state.update_data(name=value); await state.set_state(ProductStates.traffic); await message.answer("حجم محصول را به گیگابایت وارد کنید:")

@router.message(ProductStates.traffic)
async def product_traffic(message: Message, state: FSMContext):
    try: value=int(message.text); assert value>0
    except (ValueError, AssertionError): await message.answer("حجم باید عدد مثبت باشد."); return
    await state.update_data(traffic=value); await state.set_state(ProductStates.price); await message.answer("قیمت محصول را به تومان وارد کنید:")

@router.message(ProductStates.price)
async def product_price(message: Message, state: FSMContext):
    try: value=int((message.text or '').replace(',','')); assert value>0
    except (ValueError, AssertionError): await message.answer("قیمت باید عدد مثبت باشد."); return
    await state.update_data(price=value); await state.set_state(ProductStates.max_users); await message.answer("تعداد کاربران مجاز را وارد کنید:")

@router.message(ProductStates.max_users)
async def product_users(message: Message, state: FSMContext):
    try: value=int(message.text); assert value>0
    except (ValueError, AssertionError): await message.answer("تعداد کاربران باید عدد مثبت باشد."); return
    await state.update_data(max_users=value); await state.set_state(ProductStates.duration); await message.answer("مدت اعتبار را به روز وارد کنید:")

@router.message(ProductStates.duration)
async def product_duration(message: Message, state: FSMContext):
    try: value=int(message.text); assert value>0
    except (ValueError, AssertionError): await message.answer("مدت باید عدد مثبت باشد."); return
    data=await state.update_data(duration=value); data=await state.get_data()
    async with AsyncSessionLocal() as session:
        panels=(await session.scalars(select(VpnPanel).where(VpnPanel.id.in_(data['panel_ids'])))).all()
    rows=[[InlineKeyboardButton(text=f"🖥 {p.name}", callback_data=f"admin:product:server:{p.id}")] for p in panels]
    await state.set_state(ProductStates.server); await message.answer("پنل VPN را انتخاب کنید:", reply_markup=InlineKeyboardMarkup(inline_keyboard=rows))

@router.callback_query(F.data.startswith("admin:product:server:"), ProductStates.server)
async def product_server(callback: CallbackQuery, state: FSMContext):
    panel_id=int(callback.data.rsplit(':',1)[1])
    async with AsyncSessionLocal() as session: panel=await session.get(VpnPanel,panel_id)
    if panel is None: await callback.answer('پنل پیدا نشد.',show_alert=True); return
    client=None
    try:
        client=XUIClient(panel.panel_url,panel.username,decrypt_password(panel.password)); await client.connect(); inbounds=await client.get_inbounds()
    except (XUIConnectionError,ValueError,RuntimeError) as exc:
        await callback.answer(f'دریافت اینباند ناموفق بود: {exc}',show_alert=True); return
    finally:
        if client: await client.close()
    rows=[]
    for inbound in inbounds:
        iid=inbound.get('id'); remark=inbound.get('remark') or f'Inbound {iid}'; port=inbound.get('port') or '-'
        rows.append([InlineKeyboardButton(text=f'🌍 {remark} | پورت {port}',callback_data=f'admin:product:inbound:{panel_id}:{iid}')])
    if not rows:
        await callback.answer('❌ اینباندی در این پنل وجود ندارد.',show_alert=True); return
    await state.update_data(server_id=panel_id); await state.set_state(ProductStates.inbound)
    await callback.message.edit_text('📡 اینباند موردنظر محصول را انتخاب کنید:',reply_markup=InlineKeyboardMarkup(inline_keyboard=rows)); await callback.answer()

@router.callback_query(F.data.startswith('admin:product:inbound:'), ProductStates.inbound)
async def product_inbound(callback: CallbackQuery, state: FSMContext):
    _,_,_,panel_id,inbound_id=callback.data.split(':')
    async with AsyncSessionLocal() as session: panel=await session.get(VpnPanel,int(panel_id))
    if panel is None: await callback.answer('پنل پیدا نشد.',show_alert=True); return
    client=None
    try:
        client=XUIClient(panel.panel_url,panel.username,decrypt_password(panel.password)); await client.connect(); inbounds=await client.get_inbounds()
    except (XUIConnectionError,ValueError,RuntimeError) as exc:
        await callback.answer(f'دریافت اینباند ناموفق بود: {exc}',show_alert=True); return
    finally:
        if client: await client.close()
    selected=next((i for i in inbounds if str(i.get('id'))==inbound_id),None)
    if selected is None: await callback.answer('اینباند پیدا نشد.',show_alert=True); return
    await state.update_data(inbound_id=inbound_id,inbound_name=selected.get('remark') or f'Inbound {inbound_id}',inbound_port=selected.get('port'))
    await state.set_state(ProductStates.description); await callback.message.answer('توضیحات محصول را وارد کنید یا - بفرستید:'); await callback.answer()

@router.message(ProductStates.description)
async def product_description(message: Message, state: FSMContext):
    data=await state.get_data(); description='' if (message.text or '').strip()=='-' else (message.text or '').strip()
    await state.update_data(description=description); await state.set_state(ProductStates.confirm)
    text=(f"📦 پیش‌نمایش محصول\n\n📌 نام: {data['name']}\n📊 حجم: {data['traffic']} گیگابایت\n💰 قیمت: {data['price']:,} تومان\n👥 کاربران مجاز: {data['max_users']}\n⏳ اعتبار: {data['duration']} روز\n📝 توضیحات: {description or 'ندارد'}\n\nآیا محصول ثبت شود؟")
    keyboard=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="✅ ثبت نهایی",callback_data="admin:product:confirm")],[InlineKeyboardButton(text="❌ لغو",callback_data="admin:products")]])
    await message.answer(text,reply_markup=keyboard)

@router.callback_query(F.data == "admin:product:confirm", ProductStates.confirm)
async def product_confirm(callback: CallbackQuery, state: FSMContext):
    if not allowed(callback): return
    data=await state.get_data()
    async with AsyncSessionLocal() as session:
        panel=await session.get(VpnPanel,data['server_id'])
        if panel is None or not panel.is_active or not panel.is_connected:
            await callback.answer("❌ پنل دیگر فعال و متصل نیست.",show_alert=True); return
        session.add(Product(name=data['name'],service_type=data['service_type'],traffic_limit_gb=data['traffic'],price=data['price'],max_users=data['max_users'],duration_days=data['duration'],server_id=data['server_id'],inbound_id=data.get('inbound_id'),inbound_name=data.get('inbound_name'),inbound_port=data.get('inbound_port'),description=data.get('description',''),is_active=True,sort_order=0)); await session.commit()
    await state.clear(); await callback.message.edit_text("✅ محصول با موفقیت ثبت شد.",reply_markup=product_categories_keyboard()); await callback.answer()
