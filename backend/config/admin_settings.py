
import os

ADMIN_IDS = {
    int(item.strip())
    for item in os.getenv("ADMIN_IDS", "").split(",")
    if item.strip().isdigit()
}


def is_admin(telegram_id: int) -> bool:
    return telegram_id in ADMIN_IDS
