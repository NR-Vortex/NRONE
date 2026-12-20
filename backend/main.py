
from contextlib import asynccontextmanager

from fastapi import FastAPI, Header, HTTPException
from sqlalchemy import func, select

from backend.config import settings
from backend.database import init_db, close_db
from backend.database import AsyncSessionLocal
from backend.config import is_admin
from backend.models import User, Product, Subscription, WalletTransaction

# Register database models
from backend import models


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()

    yield

    await close_db()


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    debug=settings.DEBUG,
    lifespan=lifespan,
)


@app.get("/")
async def home():
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running",
    }


@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "database": "configured",
    }


def require_admin(admin_id: int | None) -> int:
    if not admin_id or not is_admin(admin_id):
        raise HTTPException(status_code=403, detail="admin access required")
    return admin_id


@app.get("/api/admin/summary")
async def admin_summary(x_admin_id: int | None = Header(default=None)):
    require_admin(x_admin_id)
    async with AsyncSessionLocal() as session:
        users = await session.scalar(select(func.count(User.id))) or 0
        products = await session.scalar(select(func.count(Product.id)).where(Product.is_active.is_(True))) or 0
        subscriptions = await session.scalar(select(func.count(Subscription.id))) or 0
        transactions = await session.scalar(select(func.count(WalletTransaction.id))) or 0
    return {"users": users, "active_products": products, "subscriptions": subscriptions, "transactions": transactions, "version": settings.APP_VERSION}
