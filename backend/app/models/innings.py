from sqlalchemy import (
    Boolean,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin


class Innings(Base, TimestampMixin):
    __tablename__ = "innings"
    __table_args__ = (
        UniqueConstraint(
            "match_id",
            "cycle_number",
            "innings_number",
            name="uq_innings_match_cycle_number",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    match_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("matches.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    cycle_number: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    innings_number: Mapped[int] = mapped_column(Integer, nullable=False)

    batting_team_name: Mapped[str] = mapped_column(String(80), nullable=False)
    batting_team_code: Mapped[str] = mapped_column(String(8), nullable=False)
    bowling_team_name: Mapped[str] = mapped_column(String(80), nullable=False)
    bowling_team_code: Mapped[str] = mapped_column(String(8), nullable=False)

    total_runs: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    wickets: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    legal_balls: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    extras_total: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    extras_wides: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    extras_noballs: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    extras_byes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    extras_legbyes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    fours: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    sixes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    striker_name: Mapped[str] = mapped_column(String(80), nullable=False)
    non_striker_name: Mapped[str] = mapped_column(String(80), nullable=False)
    current_bowler_name: Mapped[str] = mapped_column(String(80), nullable=False)
    previous_bowler_name: Mapped[str | None] = mapped_column(String(80), nullable=True)
    next_batter_index: Mapped[int] = mapped_column(Integer, default=2, nullable=False)
    next_bowler_index: Mapped[int] = mapped_column(Integer, default=1, nullable=False)

    is_completed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    match = relationship("Match", back_populates="innings_list")
    balls = relationship("Ball", back_populates="innings", order_by="Ball.seq")

    @property
    def overs_display(self) -> str:
        return f"{self.legal_balls // 6}.{self.legal_balls % 6}"

    @property
    def run_rate(self) -> float:
        if self.legal_balls == 0:
            return 0.0
        return round((self.total_runs * 6.0) / self.legal_balls, 2)
