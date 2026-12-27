from sqlalchemy import ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin


class Commentary(Base, TimestampMixin):
    __tablename__ = "commentaries"
    __table_args__ = (
        UniqueConstraint("match_id", "seq", name="uq_commentary_match_seq"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ball_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("balls.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    match_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    seq: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    source: Mapped[str] = mapped_column(String(24), default="fallback", nullable=False)  # "gemini" | "fallback"

    ball = relationship("Ball", back_populates="commentary")
