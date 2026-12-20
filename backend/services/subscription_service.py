from datetime import datetime, timezone


def get_service_usage(subscription):
    total = max(subscription.traffic_limit_gb or 0, 0)
    used = max(subscription.used_traffic_bytes or 0, 0) / (1024 ** 3)
    return {"total": total, "used": used, "remaining": max(total - used, 0)}


def get_service_status(subscription):
    if subscription.status != "active":
        return "🔴", "غیرفعال"
    if subscription.expires_at:
        expires = subscription.expires_at
        if expires.tzinfo is None:
            expires = expires.replace(tzinfo=timezone.utc)
        if expires <= datetime.now(timezone.utc):
            return "🔴", "منقضی شده"
    usage = get_service_usage(subscription)
    if usage["total"] <= 0 or usage["remaining"] <= 0:
        return "🔴", "حجم تمام شده"
    if usage["remaining"] <= usage["total"] / 2:
        return "🟡", "حجم رو به اتمام"
    return "🟢", "فعال"
