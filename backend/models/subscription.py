
from datetime import datetime, timezone

from sqlalchemy import (
    BigInteger,
    DateTime,
    ForeignKey,
    Integer,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column

from backend.database import Base


class Subscription(Base):
    __tablename__ = "subscriptions"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True,
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        index=True,
        nullable=False,
    )

    plan_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    service_type: Mapped[str] = mapped_column(String(50), default="static_ip", nullable=False)
    server_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    client_uuid: Mapped[str | None] = mapped_column(String(100), unique=True, nullable=True)
    username: Mapped[str | None] = mapped_column(String(100), nullable=True)
    price: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    status: Mapped[str] = mapped_column(
        String(30),
        default="pending",
    )

    traffic_limit_gb: Mapped[int] = mapped_column(
        Integer,
        default=0,
    )

    used_traffic_bytes: Mapped[int] = mapped_column(
        BigInteger,
        default=0,
    )

    expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
    )
