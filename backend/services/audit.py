from backend.models.access_control import AuditLog

SECRET_WORDS = ("token", "password", "secret", "api_key", "apikey", "session", "hash", "authorization")


def redact(value):
    if isinstance(value, dict):
        return {key: "[REDACTED]" if any(word in str(key).lower() for word in SECRET_WORDS) else redact(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [redact(item) for item in value]
    return value


async def write_audit(session, *, actor_telegram_id: int | None, action: str, target_type: str | None = None, target_id: str | None = None, result: str = "success", ip_address: str | None = None, metadata: dict | None = None):
    safe_metadata = redact(metadata or {})
    session.add(AuditLog(actor_telegram_id=actor_telegram_id, action=action, target_type=target_type, target_id=target_id, result=result, ip_address=ip_address, metadata_json=safe_metadata))
