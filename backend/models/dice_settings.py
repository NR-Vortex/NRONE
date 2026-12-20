from sqlalchemy import Integer
from sqlalchemy.orm import Mapped, mapped_column

from backend.database import Base


class DiceSettings(Base):
    __tablename__ = "dice_settings"

    id: Mapped[int] = mapped_column(primary_key=True)
    prize_1: Mapped[int] = mapped_column(Integer, default=3000, nullable=False)
    prize_2: Mapped[int] = mapped_column(Integer, default=5000, nullable=False)
