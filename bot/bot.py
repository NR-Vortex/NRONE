
import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from backend.config import settings
from backend.database import init_db, close_db
from backend import models

from bot.handlers.start import router as start_router
from bot.handlers.shop import router as shop_router
from bot.handlers.admin import admin_router, admin_users_router, admin_products_router, admin_vpn_router, admin_support_router
from bot.handlers.panel_admin import router as panel_admin_router
from bot.handlers.force_join import router as force_join_router
from bot.handlers.finance import router as finance_router
from bot.handlers.payment_admin import router as payment_admin_router
from bot.handlers.payment_user import router as payment_user_router
from bot.handlers.admin_broadcast import router as broadcast_router
from bot.handlers.admin_channels import router as channels_router
from bot.handlers.admin_reports import router as reports_router


async def main():
    if not settings.BOT_TOKEN:
        raise ValueError(
            "BOT_TOKEN is missing. Check your .env file."
        )

    logging.basicConfig(level=logging.INFO)

    bot = Bot(
        token=settings.BOT_TOKEN,
        default=DefaultBotProperties(
            parse_mode=ParseMode.HTML
        ),
    )

    dispatcher = Dispatcher(storage=MemoryStorage())

    dispatcher.include_router(start_router)
    dispatcher.include_router(force_join_router)
    dispatcher.include_router(finance_router)
    dispatcher.include_router(payment_admin_router)
    dispatcher.include_router(payment_user_router)
    dispatcher.include_router(broadcast_router)
    dispatcher.include_router(channels_router)
    dispatcher.include_router(reports_router)
    dispatcher.include_router(shop_router)
    dispatcher.include_router(admin_router)
    dispatcher.include_router(admin_users_router)
    dispatcher.include_router(admin_products_router)
    dispatcher.include_router(admin_vpn_router)
    dispatcher.include_router(admin_support_router)
    dispatcher.include_router(panel_admin_router)

    try:
        await init_db()

        await bot.delete_webhook(drop_pending_updates=True)

        print(f"{settings.APP_NAME} Telegram Bot v{settings.APP_VERSION} is running...")

        await dispatcher.start_polling(bot)

    finally:
        await close_db()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
