
import asyncio

from sqlalchemy import select

from backend.database import AsyncSessionLocal, init_db, close_db
from backend.models import Product


async def add_test_product():
    await init_db()

    async with AsyncSessionLocal() as session:
        result = await session.scalar(
            select(Product).where(
                Product.name == "VIP 10 گیگ ⚡",
                Product.service_type == "static_ip"
            )
        )

        if result is not None:
            result.traffic_limit_gb = 10
            result.price = 39000
            result.description = "محصول آزمایشی NRONE برای تست فرایند خرید"
            result.is_active = True
            result.sort_order = 1

            print("محصول آزمایشی قبلاً وجود داشت؛ به‌روزرسانی شد.")

        else:
            product = Product(
                name="VIP 10 گیگ ⚡",
                service_type="static_ip",
                traffic_limit_gb=10,
                price=39000,
                description="محصول آزمایشی NRONE برای تست فرایند خرید",
                is_active=True,
                sort_order=1
            )

            session.add(product)
            print("محصول آزمایشی با موفقیت ساخته شد.")

        await session.commit()

    await close_db()


if __name__ == "__main__":
    asyncio.run(add_test_product())
