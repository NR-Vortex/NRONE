from cryptography.fernet import Fernet, InvalidToken
from backend.config import settings

def get_cipher():
    if not settings.PANEL_ENCRYPTION_KEY:
        raise RuntimeError("PANEL_ENCRYPTION_KEY در فایل .env تنظیم نشده است.")
    try:
        return Fernet(settings.PANEL_ENCRYPTION_KEY.encode())
    except Exception as exc:
        raise RuntimeError("کلید رمزنگاری معتبر نیست.") from exc

def encrypt_password(password: str) -> str:
    return get_cipher().encrypt(password.encode()).decode()

def decrypt_password(encrypted_password: str) -> str:
    try:
        return get_cipher().decrypt(encrypted_password.encode()).decode()
    except InvalidToken as exc:
        raise ValueError("رمز پنل قابل رمزگشایی نیست.") from exc
