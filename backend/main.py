
from contextlib import asynccontextmanager
import hashlib
import hmac
import time
from urllib.parse import parse_qsl

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel
from fastapi.staticfiles import StaticFiles
from sqlalchemy import func, select

from backend.config import settings
from backend.database import init_db, close_db
from backend.database import AsyncSessionLocal
from backend.models import User, Product, Subscription, WalletTransaction, GiftCode, SupportTicket, ReportGroup, BotSetting, AdminRole, AdminPermission, AdminAssignment, AuditLog
from backend.services.rbac import has_permission
from backend.services.webapp_auth import create_admin_session, get_admin_session, revoke_admin_session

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

app.mount("/miniapp", StaticFiles(directory="miniapp", html=True), name="miniapp")


class SettingUpdate(BaseModel):
    value: str


@app.post("/api/auth/admin/login")
async def admin_login(x_telegram_init_data: str | None = Header(default=None, alias="X-Telegram-Init-Data")):
    async with AsyncSessionLocal() as session:
        try:
            token, telegram_id = await create_admin_session(session, x_telegram_init_data or "")
            await session.commit()
        except (ValueError, PermissionError) as exc:
            await session.rollback()
            raise HTTPException(status_code=401, detail=str(exc)) from exc
    return {"access_token": token, "token_type": "bearer", "expires_in": 900, "telegram_id": telegram_id}


@app.post("/api/auth/admin/logout")
async def admin_logout(x_admin_session: str | None = Header(default=None)):
    async with AsyncSessionLocal() as session:
        await revoke_admin_session(session, x_admin_session)
        await session.commit()
    return {"logged_out": True}


@app.get("/api/admin/settings")
async def admin_settings(x_telegram_init_data: str | None = Header(default=None, alias="X-Admin-Session")):
    await require_permission(x_telegram_init_data, "settings.view")
    async with AsyncSessionLocal() as session:
        rows = (await session.scalars(select(BotSetting).order_by(BotSetting.key))).all()
    return [{"key": row.key, "value": row.value, "updated_at": row.updated_at.isoformat()} for row in rows]


@app.put("/api/admin/settings/{key}")
async def update_admin_setting(key: str, payload: SettingUpdate, x_telegram_init_data: str | None = Header(default=None, alias="X-Admin-Session")):
    await require_permission(x_telegram_init_data, "settings.manage")
    if not key or len(key) > 100:
        raise HTTPException(status_code=400, detail="invalid setting key")
    async with AsyncSessionLocal() as session:
        row = await session.scalar(select(BotSetting).where(BotSetting.key == key))
        if row is None:
            row = BotSetting(key=key, value=payload.value)
            session.add(row)
        else:
            row.value = payload.value
        await session.commit()
    return {"key": key, "value": payload.value, "saved": True}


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


async def require_admin(session_token: str | None) -> int:
    async with AsyncSessionLocal() as session:
        try:
            row = await get_admin_session(session, session_token)
        except PermissionError as exc:
            raise HTTPException(status_code=401, detail=str(exc)) from exc
        return row.telegram_id


async def require_permission(init_data: str | None, permission: str) -> int:
    telegram_id = await require_admin(init_data)
    async with AsyncSessionLocal() as session:
        if not await has_permission(session, telegram_id, permission):
            raise HTTPException(status_code=403, detail="permission required: " + permission)
    return telegram_id


@app.get("/api/admin/rbac/roles")
async def list_roles(x_telegram_init_data: str | None = Header(default=None, alias="X-Admin-Session")):
    await require_permission(x_telegram_init_data, "roles.manage")
    async with AsyncSessionLocal() as session:
        roles = (await session.scalars(select(AdminRole).order_by(AdminRole.id))).all()
    return [{"id": r.id, "name": r.name, "description": r.description, "is_system": r.is_system} for r in roles]


@app.get("/api/admin/rbac/permissions")
async def list_permissions(x_telegram_init_data: str | None = Header(default=None, alias="X-Admin-Session")):
    await require_permission(x_telegram_init_data, "roles.manage")
    async with AsyncSessionLocal() as session:
        permissions = (await session.scalars(select(AdminPermission).order_by(AdminPermission.code))).all()
    return [{"id": p.id, "code": p.code, "description": p.description} for p in permissions]


@app.get("/api/admin/rbac/admins")
async def list_admins(x_telegram_init_data: str | None = Header(default=None, alias="X-Admin-Session")):
    await require_permission(x_telegram_init_data, "roles.manage")
    async with AsyncSessionLocal() as session:
        rows = (await session.scalars(select(AdminAssignment).order_by(AdminAssignment.telegram_id))).all()
    return [{"id": a.id, "telegram_id": a.telegram_id, "role_id": a.role_id, "is_active": a.is_active} for a in rows]


@app.get("/api/admin/audit")
async def list_audit(limit: int = 100, x_telegram_init_data: str | None = Header(default=None, alias="X-Admin-Session")):
    await require_permission(x_telegram_init_data, "audit.view")
    async with AsyncSessionLocal() as session:
        rows = (await session.scalars(select(AuditLog).order_by(AuditLog.id.desc()).limit(min(max(limit, 1), 200)))).all()
    return [{"id": a.id, "actor_telegram_id": a.actor_telegram_id, "action": a.action, "target_type": a.target_type, "target_id": a.target_id, "result": a.result, "created_at": a.created_at.isoformat()} for a in rows]


@app.get("/api/admin/summary")
async def admin_summary(x_telegram_init_data: str | None = Header(default=None, alias="X-Admin-Session")):
    await require_permission(x_telegram_init_data, "reports.view")
    async with AsyncSessionLocal() as session:
        users = await session.scalar(select(func.count(User.id))) or 0
        products = await session.scalar(select(func.count(Product.id)).where(Product.is_active.is_(True))) or 0
        subscriptions = await session.scalar(select(func.count(Subscription.id))) or 0
        transactions = await session.scalar(select(func.count(WalletTransaction.id))) or 0
    return {"users": users, "active_products": products, "subscriptions": subscriptions, "transactions": transactions, "version": settings.APP_VERSION}


@app.get("/api/admin/users")
async def admin_users(limit: int = 50, offset: int = 0, x_telegram_init_data: str | None = Header(default=None, alias="X-Admin-Session")):
    await require_permission(x_telegram_init_data, "users.view")
    limit = min(max(limit, 1), 100)
    async with AsyncSessionLocal() as session:
        rows = (await session.scalars(select(User).order_by(User.id.desc()).offset(offset).limit(limit))).all()
    return [{"id": u.id, "telegram_id": u.telegram_id, "username": u.username, "full_name": u.full_name, "balance": u.balance, "is_active": u.is_active} for u in rows]


@app.get("/api/admin/products")
async def admin_products(limit: int = 100, x_telegram_init_data: str | None = Header(default=None, alias="X-Admin-Session")):
    await require_permission(x_telegram_init_data, "products.view")
    async with AsyncSessionLocal() as session:
        rows = (await session.scalars(select(Product).order_by(Product.sort_order, Product.id.desc()).limit(min(max(limit, 1), 100)))).all()
    return [{"id": p.id, "name": p.name, "service_type": p.service_type, "price": p.price, "traffic_gb": p.traffic_limit_gb, "duration_days": p.duration_days, "is_active": p.is_active, "server_id": p.server_id, "inbound_name": p.inbound_name} for p in rows]


@app.get("/api/admin/panels")
async def admin_panels(x_telegram_init_data: str | None = Header(default=None, alias="X-Admin-Session")):
    await require_permission(x_telegram_init_data, "panels.view")
    from backend.models import VpnPanel
    async with AsyncSessionLocal() as session:
        rows = (await session.scalars(select(VpnPanel).order_by(VpnPanel.id.desc()))).all()
    return [{"id": p.id, "name": p.name, "panel_url": p.panel_url, "version": p.version, "is_enabled": p.is_enabled, "is_connected": p.is_connected} for p in rows]


@app.get("/api/admin/transactions")
async def admin_transactions(limit: int = 100, x_telegram_init_data: str | None = Header(default=None, alias="X-Admin-Session")):
    await require_permission(x_telegram_init_data, "payments.view")
    async with AsyncSessionLocal() as session:
        rows = (await session.scalars(select(WalletTransaction).order_by(WalletTransaction.id.desc()).limit(min(max(limit, 1), 100)))).all()
    return [{"id": t.id, "user_id": t.user_id, "amount": t.amount, "type": t.transaction_type, "description": t.description, "created_at": t.created_at.isoformat()} for t in rows]


@app.get("/api/admin/gifts")
async def admin_gifts(x_telegram_init_data: str | None = Header(default=None, alias="X-Admin-Session")):
    await require_permission(x_telegram_init_data, "payments.view")
    async with AsyncSessionLocal() as session:
        rows = (await session.scalars(select(GiftCode).order_by(GiftCode.id.desc()))).all()
    return [{"id": g.id, "code": g.code, "amount": g.amount, "is_active": g.is_active, "used": g.used_count, "max_uses": g.max_uses, "expires_at": g.expires_at.isoformat() if g.expires_at else None} for g in rows]


@app.get("/api/admin/tickets")
async def admin_tickets(x_telegram_init_data: str | None = Header(default=None, alias="X-Admin-Session")):
    await require_permission(x_telegram_init_data, "tickets.view")
    async with AsyncSessionLocal() as session:
        rows = (await session.scalars(select(SupportTicket).order_by(SupportTicket.id.desc()).limit(100))).all()
    return [{"id": t.id, "user_id": t.user_id, "message": t.message, "status": t.status, "created_at": t.created_at.isoformat()} for t in rows]


@app.get("/api/admin/report-group")
async def admin_report_group(x_telegram_init_data: str | None = Header(default=None, alias="X-Admin-Session")):
    await require_permission(x_telegram_init_data, "reports.view")
    async with AsyncSessionLocal() as session:
        group = await session.scalar(select(ReportGroup).where(ReportGroup.is_active.is_(True)).limit(1))
    return {"connected": bool(group), "chat_id": group.chat_id if group else None, "title": group.title if group else None}
