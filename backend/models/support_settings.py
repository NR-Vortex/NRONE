from sqlalchemy import Boolean, Integer, Text
from sqlalchemy.orm import Mapped, mapped_column
from backend.database import Base


class SupportSettings(Base):
    __tablename__ = "support_settings"
    id: Mapped[int] = mapped_column(primary_key=True)
    support_username: Mapped[str] = mapped_column(Text, default="NroneSupport", nullable=False)
    support_text: Mapped[str] = mapped_column(Text, default="پیام خود را برای پشتیبانی ارسال کنید.", nullable=False)
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
