import enum
from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, Enum, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin


class MatchStatus(str, enum.Enum):
    UPCOMING = "UPCOMING"
    LIVE = "LIVE"
    INNINGS_BREAK = "INNINGS_BREAK"
    COMPLETED = "COMPLETED"


class Match(Base, TimestampMixin):
    __tablename__ = "matches"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    format: Mapped[str] = mapped_column(String(24), default="T10", nullable=False)
    venue: Mapped[str] = mapped_column(String(160), nullable=False)
    series: Mapped[str] = mapped_column(String(120), default="Krikbuzz Premier Series", nullable=False)

    team_a_name: Mapped[str] = mapped_column(String(80), nullable=False)
    team_a_code: Mapped[str] = mapped_column(String(8), nullable=False)
    team_a_color: Mapped[str] = mapped_column(String(16), default="#00E676", nullable=False)
    team_a_squad: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)

    team_b_name: Mapped[str] = mapped_column(String(80), nullable=False)
    team_b_code: Mapped[str] = mapped_column(String(8), nullable=False)
    team_b_color: Mapped[str] = mapped_column(String(16), default="#38BDF8", nullable=False)
    team_b_squad: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)

    overs_per_innings: Mapped[int] = mapped_column(Integer, default=10, nullable=False)
    status: Mapped[MatchStatus] = mapped_column(
        Enum(MatchStatus, name="match_status", native_enum=False),
        default=MatchStatus.LIVE,
        nullable=False,
        index=True,
    )
    current_innings: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    cycle_number: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    last_seq: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    target_runs: Mapped[int | None] = mapped_column(Integer, nullable=True)
    result_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    winner_code: Mapped[str | None] = mapped_column(String(8), nullable=True)
    is_auto_simulated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    toss_text: Mapped[str | None] = mapped_column(String(180), nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    innings_list = relationship(
        "Innings",
        back_populates="match",
        order_by="Innings.innings_number",
        cascade="all, delete-orphan",
    )
    balls = relationship(
        "Ball",
        back_populates="match",
        order_by="Ball.seq",
        cascade="all, delete-orphan",
    )
    predictions = relationship("Prediction", back_populates="match", cascade="all, delete-orphan")
    chat_messages = relationship("ChatMessage", back_populates="match", cascade="all, delete-orphan")
