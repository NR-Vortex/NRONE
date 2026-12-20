"""Idempotent RBAC bootstrap; run after ``alembic upgrade head``."""
import asyncio
from backend.config import settings
from backend.database import AsyncSessionLocal
from backend.services.rbac import seed_rbac

async def main():
    async with AsyncSessionLocal() as session:
        await seed_rbac(session, settings.admin_ids_list)
        await session.commit()
    print("RBAC bootstrap completed")

if __name__ == "__main__":
    asyncio.run(main())
