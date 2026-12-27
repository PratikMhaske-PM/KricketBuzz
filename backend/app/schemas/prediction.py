import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


AllowedBucket = Literal["0-5", "6-10", "11+"]


class PredictionCreateRequest(BaseModel):
    innings_number: int = Field(..., ge=1, le=2)
    over_number: int = Field(..., ge=1, le=50)
    bucket: AllowedBucket


class PredictionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    match_id: str
    cycle_number: int
    innings_number: int
    over_number: int
    bucket: str
    status: str
    actual_runs: int | None
    actual_bucket: str | None
    points_awarded: int
    created_at: datetime
    settled_at: datetime | None


class LeaderboardEntryOut(BaseModel):
    rank: int
    user_id: uuid.UUID
    username: str
    points: int
    exact_hits: int
    adjacent_hits: int
    total_predictions: int
    settled_predictions: int


class LeaderboardResponse(BaseModel):
    match_id: str
    updated_at: datetime
    entries: list[LeaderboardEntryOut]
