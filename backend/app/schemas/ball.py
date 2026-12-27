from datetime import datetime

from pydantic import BaseModel, ConfigDict


class BallOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    type: str = "ball"
    id: int
    match_id: str
    cycle_number: int
    seq: int
    innings_number: int
    over_number: int
    ball_in_over: int
    over_label: str
    batter_name: str
    non_striker_name: str
    bowler_name: str
    runs_batter: int
    runs_extras: int
    runs_total: int
    is_legal: bool
    extra_type: str
    is_four: bool
    is_six: bool
    is_wicket: bool
    wicket_type: str | None
    dismissed_batter: str | None
    short_label: str
    description: str
    team_runs_after: int
    team_wickets_after: int
    overs_after: str
    commentary: str | None = None
    commentary_source: str | None = None
    created_at: datetime


class BallsResponse(BaseModel):
    match_id: str
    since: int
    last_seq: int
    count: int
    balls: list[BallOut]
