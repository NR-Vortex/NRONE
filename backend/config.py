
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "NR TEAM"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False

    DATABASE_URL: str = "sqlite+aiosqlite:///./data/bot.db"

    BOT_TOKEN: str = ""
    ADMIN_IDS: str = ""

    # کلید رمزنگاری اطلاعات حساس پنل‌ها
    PANEL_ENCRYPTION_KEY: str = ""
    MINIAPP_DOMAIN: str = ""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def admin_ids_list(self) -> list[int]:
        return [
            int(item.strip())
            for item in self.ADMIN_IDS.split(",")
            if item.strip().isdigit()
        ]


settings = Settings()


def is_admin(telegram_id: int) -> bool:
    return telegram_id in settings.admin_ids_list
