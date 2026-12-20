from datetime import date
from sqlalchemy import Date, ForeignKey, Integer, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from backend.database import Base

class DicePlay(Base):
    __tablename__ = "dice_plays"
    __table_args__ = (UniqueConstraint("user_id", "play_date", name="uq_dice_user_day"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    play_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    dice_value: Mapped[int] = mapped_column(Integer, nullable=False)
    prize: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
