
from aiogram import Router, F
from aiogram.types import CallbackQuery, Message
from aiogram.filters import Command
from aiogram.exceptions import TelegramBadRequest
from backend.config import settings

from backend.config import is_admin
from bot.keyboards.admin import (
    admin_main_keyboard,
    admin_back_keyboard,
    shutdown_confirm_keyboard,
)

router = Router()
ADMIN_PANELS = {}

async def show_admin_panel(message: Message, text: str, keyboard=None):
    old_id = ADMIN_PANELS.get(message.chat.id)
    if old_id:
        try: await message.bot.delete_message(message.chat.id, old_id)
        except TelegramBadRequest: pass
    new_message = await message.answer(text, reply_markup=keyboard)
    ADMIN_PANELS[message.chat.id] = new_message.message_id
    return new_message

async def edit_admin_panel(callback: CallbackQuery, text: str, keyboard=None):
    try:
        await callback.message.edit_text(text, reply_markup=keyboard)
        ADMIN_PANELS[callback.message.chat.id] = callback.message.message_id
    except TelegramBadRequest as error:
        if "message is not modified" not in str(error).lower():
            new_message = await callback.message.answer(text, reply_markup=keyboard)
            ADMIN_PANELS[callback.message.chat.id] = new_message.message_id
            try: await callback.message.delete()
            except TelegramBadRequest: pass
    await callback.answer()

SECTIONS = {
    "users": "👥 مدیریت کاربران",
    "products": "📦 مدیریت محصولات",
    "support": "🎧 مدیریت پشتیبانی",
    "payments": "💳 مدیریت پرداخت",
    "channels": "📢 مدیریت کانال‌ها",
    "vpn": "🖥 تنظیم پنل VPN",
    "finance": "💰 مدیریت مالی",
    "broadcast": "📣 پیام همگانی",
    "reports": "📊 گزارشات",
    "system": "⚙️ تنظیمات سیستم",
    "help": "📚 راهنمای مدیریت",
}


@router.message(Command("admin"))
async def admin_panel(message: Message):
    if not is_admin(message.from_user.id):
        await message.answer(
            "⛔ دسترسی ندارید.\n\n"
            f"Chat ID شما: <code>{message.from_user.id}</code>\n"
            "این Chat ID را در ADMIN_IDS سرور قرار دهید."
        )
        return

    await show_admin_panel(
        message,
        "⚙️ پنل مدیریت NR TEAM\n\n"
        "لطفاً بخش مورد نظر را انتخاب کنید:",
        admin_main_keyboard()
    )


@router.callback_query(F.data == "admin:home")
async def admin_home(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ دسترسی ندارید.", show_alert=True)
        return

    await edit_admin_panel(
        callback,
        "⚙️ پنل مدیریت NR TEAM\n\n"
        "لطفاً بخش مورد نظر را انتخاب کنید:",
        admin_main_keyboard()
    )

@router.callback_query(F.data == "admin_panel")
async def back_to_admin_panel(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ دسترسی ندارید.", show_alert=True)
        return
    await edit_admin_panel(
        callback,
        "⚙️ پنل مدیریت NR TEAM\n\nلطفاً بخش موردنظر را انتخاب کنید:",
        admin_main_keyboard(),
    )


@router.callback_query(
    F.data.startswith("admin:")
    & ~F.data.startswith("admin:users")
    & ~F.data.startswith("admin:user_")
    & ~F.data.startswith("admin:user:")
    & ~F.data.startswith("admin:stats:")
    & ~F.data.startswith("admin:product")
    & ~F.data.startswith("admin:vpn")
    & ~F.data.startswith("admin:support")
    & ~F.data.startswith("admin:channels")
    & ~F.data.startswith("admin:reports")
)
async def admin_sections(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ دسترسی ندارید.", show_alert=True)
        return

    section = callback.data.split(":", 1)[1]

    if section == "shutdown":
        await edit_admin_panel(
            callback,
            "⚠️ مدیریت وضعیت ربات\n\n"
            "آیا مطمئن هستید که می‌خواهید عملیات توقف را انجام دهید؟\n\n"
            "توقف واقعی ربات باید از طریق سرویس اجرا انجام شود.",
            shutdown_confirm_keyboard()
        )
        return

    if section in SECTIONS:
        if section == "system":
            await edit_admin_panel(
                callback,
                "⚙️ تنظیمات سیستم NR TEAM\n\n"
                f"نسخه ربات: {settings.APP_VERSION}\n"
                f"نام سیستم: {settings.APP_NAME}\n"
                "پایگاه‌داده: SQLite\n"
                "وضعیت اجرا: فعال\n\n"
                "آپدیت امن از طریق دستور سرور انجام می‌شود:\n"
                "<code>nrone update</code>",
                admin_back_keyboard(),
            )
            return
        if section == "help":
            await edit_admin_panel(
                callback,
                "📚 راهنمای مدیریت NR TEAM\n\n"
                "۱. ابتدا پنل VPN را ثبت و متصل کنید.\n"
                "۲. محصولات و Inbound را بسازید.\n"
                "۳. روش پرداخت را از امور مالی تنظیم کنید.\n"
                "۴. گروه گزارش و پشتیبانی را متصل کنید.\n"
                "۵. قبل از فروش، یک خرید آزمایشی انجام دهید.",
                admin_back_keyboard(),
            )
            return
        await edit_admin_panel(
            callback,
            f"{SECTIONS[section]}\n\n"
            "🚧 این بخش در حال آماده‌سازی است.",
            admin_back_keyboard()
        )
        return

    await callback.answer("گزینه نامعتبر است.", show_alert=True)


@router.callback_query(F.data == "admin:shutdown_confirm")
async def shutdown_confirm(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ دسترسی ندارید.", show_alert=True)
        return

    await edit_admin_panel(
        callback,
        "⚠️ درخواست توقف ربات تأیید شد.\n\n"
        "برای توقف کامل، سرویس ربات باید توسط مدیر سرور "
        "از طریق systemd یا Docker متوقف شود.\n\n"
        "این دکمه به‌تنهایی پردازش ربات را متوقف نمی‌کند."
    )
    await callback.answer("درخواست ثبت شد.")
