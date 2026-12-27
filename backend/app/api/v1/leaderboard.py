from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.prediction import LeaderboardResponse
from app.services.leaderboard_service import get_match_leaderboard

router = APIRouter(prefix="/api/matches", tags=["Leaderboard"])


@router.get("/{match_id}/leaderboard", response_model=LeaderboardResponse)
async def leaderboard(
    match_id: str,
    db: Annotated[AsyncSession, Depends(get_db)],
    limit: int = Query(default=50, ge=1, le=200),
) -> LeaderboardResponse:
    return await get_match_leaderboard(db, match_id, limit=limit)
