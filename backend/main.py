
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
from backend.config import is_admin
from backend.models import User, Product, Subscription, WalletTransaction, GiftCode, SupportTicket, ReportGroup, BotSetting, AdminRole, AdminPermission, AdminAssignment, AuditLog
from backend.services.rbac import has_permission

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


@app.get("/api/admin/settings")
async def admin_settings(x_telegram_init_data: str | None = Header(default=None)):
    require_admin(x_telegram_init_data)
    async with AsyncSessionLocal() as session:
        rows = (await session.scalars(select(BotSetting).order_by(BotSetting.key))).all()
    return [{"key": row.key, "value": row.value, "updated_at": row.updated_at.isoformat()} for row in rows]


@app.put("/api/admin/settings/{key}")
async def update_admin_setting(key: str, payload: SettingUpdate, x_telegram_init_data: str | None = Header(default=None)):
    require_admin(x_telegram_init_data)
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


def require_admin(init_data: str | None) -> int:
    if not init_data or not settings.BOT_TOKEN:
        raise HTTPException(status_code=401, detail="Telegram authentication required")
    values = dict(parse_qsl(init_data, keep_blank_values=True))
    received_hash = values.pop("hash", "")
    auth_date = int(values.get("auth_date", "0") or 0)
    if not received_hash or time.time() - auth_date > 86400:
        raise HTTPException(status_code=401, detail="expired Telegram session")
    check_string = "\n".join(f"{key}={values[key]}" for key in sorted(values))
    secret = hmac.new(b"WebAppData", settings.BOT_TOKEN.encode(), hashlib.sha256).digest()
    expected = hmac.new(secret, check_string.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, received_hash):
        raise HTTPException(status_code=401, detail="invalid Telegram signature")
    import json
    try:
        telegram_id = int(json.loads(values.get("user", "{}"))["id"])
    except (ValueError, KeyError, TypeError, json.JSONDecodeError):
        raise HTTPException(status_code=401, detail="invalid Telegram user")
    if not is_admin(telegram_id):
        raise HTTPException(status_code=403, detail="admin access required")
    return telegram_id


async def require_permission(init_data: str | None, permission: str) -> int:
    telegram_id = require_admin(init_data)
    async with AsyncSessionLocal() as session:
        if not await has_permission(session, telegram_id, permission):
            raise HTTPException(status_code=403, detail="permission required: " + permission)
    return telegram_id


@app.get("/api/admin/rbac/roles")
async def list_roles(x_telegram_init_data: str | None = Header(default=None)):
    await require_permission(x_telegram_init_data, "roles.manage")
    async with AsyncSessionLocal() as session:
        roles = (await session.scalars(select(AdminRole).order_by(AdminRole.id))).all()
    return [{"id": r.id, "name": r.name, "description": r.description, "is_system": r.is_system} for r in roles]


@app.get("/api/admin/rbac/permissions")
async def list_permissions(x_telegram_init_data: str | None = Header(default=None)):
    await require_permission(x_telegram_init_data, "roles.manage")
    async with AsyncSessionLocal() as session:
        permissions = (await session.scalars(select(AdminPermission).order_by(AdminPermission.code))).all()
    return [{"id": p.id, "code": p.code, "description": p.description} for p in permissions]


@app.get("/api/admin/rbac/admins")
async def list_admins(x_telegram_init_data: str | None = Header(default=None)):
    await require_permission(x_telegram_init_data, "roles.manage")
    async with AsyncSessionLocal() as session:
        rows = (await session.scalars(select(AdminAssignment).order_by(AdminAssignment.telegram_id))).all()
    return [{"id": a.id, "telegram_id": a.telegram_id, "role_id": a.role_id, "is_active": a.is_active} for a in rows]


@app.get("/api/admin/audit")
async def list_audit(limit: int = 100, x_telegram_init_data: str | None = Header(default=None)):
    await require_permission(x_telegram_init_data, "audit.view")
    async with AsyncSessionLocal() as session:
        rows = (await session.scalars(select(AuditLog).order_by(AuditLog.id.desc()).limit(min(max(limit, 1), 200)))).all()
    return [{"id": a.id, "actor_telegram_id": a.actor_telegram_id, "action": a.action, "target_type": a.target_type, "target_id": a.target_id, "result": a.result, "created_at": a.created_at.isoformat()} for a in rows]


@app.get("/api/admin/summary")
async def admin_summary(x_telegram_init_data: str | None = Header(default=None)):
    require_admin(x_telegram_init_data)
    async with AsyncSessionLocal() as session:
        users = await session.scalar(select(func.count(User.id))) or 0
        products = await session.scalar(select(func.count(Product.id)).where(Product.is_active.is_(True))) or 0
        subscriptions = await session.scalar(select(func.count(Subscription.id))) or 0
        transactions = await session.scalar(select(func.count(WalletTransaction.id))) or 0
    return {"users": users, "active_products": products, "subscriptions": subscriptions, "transactions": transactions, "version": settings.APP_VERSION}


@app.get("/api/admin/users")
async def admin_users(limit: int = 50, offset: int = 0, x_telegram_init_data: str | None = Header(default=None)):
    require_admin(x_telegram_init_data)
    limit = min(max(limit, 1), 100)
    async with AsyncSessionLocal() as session:
        rows = (await session.scalars(select(User).order_by(User.id.desc()).offset(offset).limit(limit))).all()
    return [{"id": u.id, "telegram_id": u.telegram_id, "username": u.username, "full_name": u.full_name, "balance": u.balance, "is_active": u.is_active} for u in rows]


@app.get("/api/admin/products")
async def admin_products(limit: int = 100, x_telegram_init_data: str | None = Header(default=None)):
    require_admin(x_telegram_init_data)
    async with AsyncSessionLocal() as session:
        rows = (await session.scalars(select(Product).order_by(Product.sort_order, Product.id.desc()).limit(min(max(limit, 1), 100)))).all()
    return [{"id": p.id, "name": p.name, "service_type": p.service_type, "price": p.price, "traffic_gb": p.traffic_limit_gb, "duration_days": p.duration_days, "is_active": p.is_active, "server_id": p.server_id, "inbound_name": p.inbound_name} for p in rows]


@app.get("/api/admin/panels")
async def admin_panels(x_telegram_init_data: str | None = Header(default=None)):
    require_admin(x_telegram_init_data)
    from backend.models import VpnPanel
    async with AsyncSessionLocal() as session:
        rows = (await session.scalars(select(VpnPanel).order_by(VpnPanel.id.desc()))).all()
    return [{"id": p.id, "name": p.name, "panel_url": p.panel_url, "version": p.version, "is_enabled": p.is_enabled, "is_connected": p.is_connected} for p in rows]


@app.get("/api/admin/transactions")
async def admin_transactions(limit: int = 100, x_telegram_init_data: str | None = Header(default=None)):
    require_admin(x_telegram_init_data)
    async with AsyncSessionLocal() as session:
        rows = (await session.scalars(select(WalletTransaction).order_by(WalletTransaction.id.desc()).limit(min(max(limit, 1), 100)))).all()
    return [{"id": t.id, "user_id": t.user_id, "amount": t.amount, "type": t.transaction_type, "description": t.description, "created_at": t.created_at.isoformat()} for t in rows]


@app.get("/api/admin/gifts")
async def admin_gifts(x_telegram_init_data: str | None = Header(default=None)):
    require_admin(x_telegram_init_data)
    async with AsyncSessionLocal() as session:
        rows = (await session.scalars(select(GiftCode).order_by(GiftCode.id.desc()))).all()
    return [{"id": g.id, "code": g.code, "amount": g.amount, "is_active": g.is_active, "used": g.used_count, "max_uses": g.max_uses, "expires_at": g.expires_at.isoformat() if g.expires_at else None} for g in rows]


@app.get("/api/admin/tickets")
async def admin_tickets(x_telegram_init_data: str | None = Header(default=None)):
    require_admin(x_telegram_init_data)
    async with AsyncSessionLocal() as session:
        rows = (await session.scalars(select(SupportTicket).order_by(SupportTicket.id.desc()).limit(100))).all()
    return [{"id": t.id, "user_id": t.user_id, "message": t.message, "status": t.status, "created_at": t.created_at.isoformat()} for t in rows]


@app.get("/api/admin/report-group")
async def admin_report_group(x_telegram_init_data: str | None = Header(default=None)):
    require_admin(x_telegram_init_data)
    async with AsyncSessionLocal() as session:
        group = await session.scalar(select(ReportGroup).where(ReportGroup.is_active.is_(True)).limit(1))
    return {"connected": bool(group), "chat_id": group.chat_id if group else None, "title": group.title if group else None}
