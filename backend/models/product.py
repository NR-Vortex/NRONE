
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    DateTime,
    Integer,
    String,
    Text,
    ForeignKey,
)
from sqlalchemy.orm import Mapped, mapped_column

from backend.database import Base


class Product(Base):
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True
    )

    name: Mapped[str] = mapped_column(
        String(150),
        nullable=False
    )

    service_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True
    )

    traffic_limit_gb: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0
    )

    price: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )
    max_users: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    duration_days: Mapped[int] = mapped_column(Integer, default=30, nullable=False)
    server_id: Mapped[int | None] = mapped_column(ForeignKey("vpn_panels.id"), nullable=True)
    inbound_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    inbound_name: Mapped[str | None] = mapped_column(String(150), nullable=True)
    inbound_port: Mapped[int | None] = mapped_column(Integer, nullable=True)

    description: Mapped[str] = mapped_column(
        Text,
        default=""
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        index=True
    )

    sort_order: Mapped[int] = mapped_column(
        Integer,
        default=0
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc)
    )
