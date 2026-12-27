from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class BatterStatOut(BaseModel):
    name: str
    runs: int
    balls: int
    fours: int
    sixes: int
    strike_rate: float
    is_striker: bool = False
    is_out: bool = False
    dismissal_text: str | None = None


class BowlerStatOut(BaseModel):
    name: str
    overs: str
    maidens: int
    runs: int
    wickets: int
    economy: float
    is_current: bool = False


class PartnershipOut(BaseModel):
    batter_one: str
    batter_two: str
    runs: int
    balls: int
    wicket_number: int
    is_current: bool = False


class OverSummaryOut(BaseModel):
    innings_number: int
    over_number: int
    runs: int
    wickets: int
    balls: list[str]
    is_completed: bool
    cumulative_runs: int


class InningsSummaryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    innings_number: int
    batting_team_name: str
    batting_team_code: str
    bowling_team_name: str
    bowling_team_code: str
    total_runs: int
    wickets: int
    legal_balls: int
    overs: str
    run_rate: float
    extras_total: int
    extras_wides: int
    extras_noballs: int
    extras_byes: int
    extras_legbyes: int
    fours: int
    sixes: int
    striker_name: str
    non_striker_name: str
    current_bowler_name: str
    is_completed: bool


class MatchSummaryOut(BaseModel):
    id: str
    title: str
    format: str
    venue: str
    series: str
    status: str
    team_a_name: str
    team_a_code: str
    team_a_color: str
    team_b_name: str
    team_b_code: str
    team_b_color: str
    overs_per_innings: int
    current_innings: int
    cycle_number: int
    last_seq: int
    target_runs: int | None
    required_run_rate: float | None = None
    result_text: str | None
    winner_code: str | None
    toss_text: str | None
    is_auto_simulated: bool
    innings: list[InningsSummaryOut] = Field(default_factory=list)
    active_over: int
    updated_at: datetime


class MatchDetailOut(MatchSummaryOut):
    current_batters: list[BatterStatOut] = Field(default_factory=list)
    current_bowler: BowlerStatOut | None = None
    batting_card: list[BatterStatOut] = Field(default_factory=list)
    bowling_card: list[BowlerStatOut] = Field(default_factory=list)
    recent_overs: list[OverSummaryOut] = Field(default_factory=list)
    partnerships: list[PartnershipOut] = Field(default_factory=list)
    run_rate_progression: list[dict] = Field(default_factory=list)


class SimulateRequest(BaseModel):
    action: str = Field(default="ball", pattern=r"^(ball|burst|reset|toggle_auto)$")
    count: int = Field(default=1, ge=1, le=20)
    outcome: str | None = Field(
        default=None,
        description="Optional forced outcome: 0, 1, 2, 3, 4, 6, W, WD, NB, B, LB",
    )
    auto_simulated: bool | None = None


class SimulateResponse(BaseModel):
    match_id: str
    action: str
    generated_balls: int
    last_seq: int
    status: str
    message: str
