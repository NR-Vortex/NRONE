from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column
from backend.database import Base

class ReportTopic(Base):
    __tablename__ = "report_topics"
    id: Mapped[int] = mapped_column(primary_key=True)
    group_id: Mapped[int] = mapped_column(ForeignKey("report_groups.id"), nullable=False)
    topic_key: Mapped[str] = mapped_column(String(50), nullable=False)
    topic_name: Mapped[str] = mapped_column(String(100), nullable=False)
    message_thread_id: Mapped[int | None] = mapped_column(Integer)
