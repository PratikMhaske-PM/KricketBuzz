import enum

from sqlalchemy import (
    Boolean,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin


class ExtraType(str, enum.Enum):
    NONE = "NONE"
    WIDE = "WIDE"
    NO_BALL = "NO_BALL"
    BYE = "BYE"
    LEG_BYE = "LEG_BYE"


class Ball(Base, TimestampMixin):
    __tablename__ = "balls"
    __table_args__ = (
        UniqueConstraint("match_id", "seq", name="uq_balls_match_seq"),
        Index("ix_balls_match_cycle_innings_over", "match_id", "cycle_number", "innings_number", "over_number"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    match_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("matches.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    innings_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("innings.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    cycle_number: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    seq: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    innings_number: Mapped[int] = mapped_column(Integer, nullable=False)
    over_number: Mapped[int] = mapped_column(Integer, nullable=False)  # 1-indexed over
    ball_in_over: Mapped[int] = mapped_column(Integer, nullable=False)  # 1..6 legal index (0 if extra before 1st legal)
    over_label: Mapped[str] = mapped_column(String(16), nullable=False)  # e.g. "3.4"

    batter_name: Mapped[str] = mapped_column(String(80), nullable=False)
    non_striker_name: Mapped[str] = mapped_column(String(80), nullable=False)
    bowler_name: Mapped[str] = mapped_column(String(80), nullable=False)

    runs_batter: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    runs_extras: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    runs_total: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_legal: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    extra_type: Mapped[ExtraType] = mapped_column(
        Enum(ExtraType, name="extra_type", native_enum=False),
        default=ExtraType.NONE,
        nullable=False,
    )

    is_four: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_six: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_wicket: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    wicket_type: Mapped[str | None] = mapped_column(String(40), nullable=True)
    dismissed_batter: Mapped[str | None] = mapped_column(String(80), nullable=True)
    bowler_credited_wicket: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    short_label: Mapped[str] = mapped_column(String(12), nullable=False)  # e.g. "0", "4", "6", "W", "1wd"
    description: Mapped[str] = mapped_column(String(240), nullable=False)

    team_runs_after: Mapped[int] = mapped_column(Integer, nullable=False)
    team_wickets_after: Mapped[int] = mapped_column(Integer, nullable=False)
    overs_after: Mapped[str] = mapped_column(String(16), nullable=False)

    match = relationship("Match", back_populates="balls")
    innings = relationship("Innings", back_populates="balls")
    commentary = relationship(
        "Commentary",
        back_populates="ball",
        uselist=False,
        cascade="all, delete-orphan",
    )
