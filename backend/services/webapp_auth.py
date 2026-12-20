from __future__ import annotations

import hashlib
import hmac
import json
import secrets
import time
from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qsl

from sqlalchemy import select

from backend.config import settings
from backend.models.access_control import AdminAssignment, AdminSession

SESSION_TTL_SECONDS = 900
MAX_INIT_DATA_AGE_SECONDS = 300
MAX_FUTURE_SKEW_SECONDS = 30


def validate_telegram_init_data(init_data: str) -> int:
    if not init_data or not settings.BOT_TOKEN:
        raise ValueError("Telegram initData is required")
    values = dict(parse_qsl(init_data, keep_blank_values=True))
    received_hash = values.pop("hash", "")
    try:
        auth_date = int(values.get("auth_date", "0"))
    except ValueError as exc:
        raise ValueError("invalid auth_date") from exc
    now = int(time.time())
    if auth_date > now + MAX_FUTURE_SKEW_SECONDS:
        raise ValueError("auth_date is in the future")
    if now - auth_date > MAX_INIT_DATA_AGE_SECONDS:
        raise ValueError("initData expired")
    check_string = "\n".join(f"{key}={values[key]}" for key in sorted(values))
    secret_key = hmac.new(b"WebAppData", settings.BOT_TOKEN.encode(), hashlib.sha256).digest()
    expected_hash = hmac.new(secret_key, check_string.encode(), hashlib.sha256).hexdigest()
    if not received_hash or not hmac.compare_digest(expected_hash, received_hash):
        raise ValueError("invalid Telegram signature")
    try:
        return int(json.loads(values.get("user", "{}"))["id"])
    except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
        raise ValueError("invalid Telegram user") from exc


def hash_session_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


async def create_admin_session(session, init_data: str) -> tuple[str, int]:
    telegram_id = validate_telegram_init_data(init_data)
    assignment = await session.scalar(select(AdminAssignment).where(AdminAssignment.telegram_id == telegram_id, AdminAssignment.is_active.is_(True)))
    if assignment is None:
        raise PermissionError("active admin assignment required")
    raw_token = secrets.token_urlsafe(48)
    now = datetime.now(timezone.utc)
    session.add(AdminSession(session_hash=hash_session_token(raw_token), telegram_id=telegram_id, auth_date=now, expires_at=now + timedelta(seconds=SESSION_TTL_SECONDS)))
    await session.flush()
    return raw_token, telegram_id


async def get_admin_session(session, raw_token: str | None) -> AdminSession:
    if not raw_token:
        raise PermissionError("session required")
    row = await session.scalar(select(AdminSession).where(AdminSession.session_hash == hash_session_token(raw_token)))
    now = datetime.now(timezone.utc)
    if row is None or row.revoked_at is not None or row.expires_at <= now:
        raise PermissionError("session expired or revoked")
    assignment = await session.scalar(select(AdminAssignment).where(AdminAssignment.telegram_id == row.telegram_id, AdminAssignment.is_active.is_(True)))
    if assignment is None:
        raise PermissionError("admin assignment disabled")
    return row


async def revoke_admin_session(session, raw_token: str | None) -> None:
    row = await session.scalar(select(AdminSession).where(AdminSession.session_hash == hash_session_token(raw_token or "")))
    if row is not None and row.revoked_at is None:
        row.revoked_at = datetime.now(timezone.utc)
