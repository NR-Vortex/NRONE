from backend.models.access_control import AuditLog


async def write_audit(session, *, actor_telegram_id: int | None, action: str, target_type: str | None = None, target_id: str | None = None, result: str = "success", ip_address: str | None = None, metadata: dict | None = None):
    safe_metadata = {}
    for key, value in (metadata or {}).items():
        if any(secret in key.lower() for secret in ("token", "password", "secret", "api_key")):
            continue
        safe_metadata[key] = value
    session.add(AuditLog(actor_telegram_id=actor_telegram_id, action=action, target_type=target_type, target_id=target_id, result=result, ip_address=ip_address, metadata_json=safe_metadata))
