
from pathlib import Path

from sqlalchemy.ext.asyncio import (
    create_async_engine,
    async_sessionmaker,
    AsyncSession,
)
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy import text
import os

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

DATABASE_URL = f"sqlite+aiosqlite:///{DATA_DIR / 'bot.db'}"


engine = create_async_engine(
    DATABASE_URL,
    echo=False,
)


AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


class Base(DeclarativeBase):
    pass


async def get_db():
    async with AsyncSessionLocal() as session:
        yield session


async def init_db():
    """Initialize runtime database state.

    Schema creation is intentionally not performed here. Production and normal
    startup must run ``alembic upgrade head`` first. The opt-in escape hatch is
    limited to local development and must be explicitly enabled.
    """
    if os.getenv("NRONE_DEV_AUTO_CREATE_SCHEMA") == "1":
        import backend.models  # noqa: F401
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
        await migrate_payment_methods()
        await migrate_products()
    # RBAC seeding is also an explicit deployment step after migrations. This
    # prevents a broken/empty schema from being silently created at startup.

async def migrate_payment_methods():
    async with engine.begin() as connection:
        result = await connection.execute(text("PRAGMA table_info(payment_methods)"))
        columns = {row[1] for row in result.fetchall()}
        if "method_type" not in columns:
            await connection.execute(text("ALTER TABLE payment_methods ADD COLUMN method_type VARCHAR(30) NOT NULL DEFAULT 'manual'"))
        if "config" not in columns:
            await connection.execute(text("ALTER TABLE payment_methods ADD COLUMN config TEXT NOT NULL DEFAULT '{}'"))

async def migrate_products():
    async with engine.begin() as connection:
        result = await connection.execute(text("PRAGMA table_info(products)"))
        columns = {row[1] for row in result.fetchall()}
        if "max_users" not in columns:
            await connection.execute(text("ALTER TABLE products ADD COLUMN max_users INTEGER NOT NULL DEFAULT 1"))
        if "duration_days" not in columns:
            await connection.execute(text("ALTER TABLE products ADD COLUMN duration_days INTEGER NOT NULL DEFAULT 30"))
        if "server_id" not in columns:
            await connection.execute(text("ALTER TABLE products ADD COLUMN server_id INTEGER"))
        if "inbound_id" not in columns:
            await connection.execute(text("ALTER TABLE products ADD COLUMN inbound_id VARCHAR(100)"))
        if "inbound_name" not in columns:
            await connection.execute(text("ALTER TABLE products ADD COLUMN inbound_name VARCHAR(150)"))
        if "inbound_port" not in columns:
            await connection.execute(text("ALTER TABLE products ADD COLUMN inbound_port INTEGER"))


async def close_db():
    await engine.dispose()
from pathlib import Path

