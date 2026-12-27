from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.ball import BallsResponse
from app.schemas.match import MatchDetailOut, MatchSummaryOut
from app.services.match_service import get_balls_since, get_match_detail, list_matches

router = APIRouter(prefix="/api/matches", tags=["Matches"])


@router.get("", response_model=list[MatchSummaryOut])
async def get_matches(
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[MatchSummaryOut]:
    return await list_matches(db)


@router.get("/{match_id}", response_model=MatchDetailOut)
async def get_match(
    match_id: str,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> MatchDetailOut:
    return await get_match_detail(db, match_id)


@router.get("/{match_id}/balls", response_model=BallsResponse)
async def get_match_balls(
    match_id: str,
    db: Annotated[AsyncSession, Depends(get_db)],
    since: int = Query(default=0, ge=0),
    limit: int = Query(default=500, ge=1, le=2000),
) -> BallsResponse:
    last_seq, balls = await get_balls_since(db, match_id, since=since, limit=limit)
    return BallsResponse(
        match_id=match_id,
        since=since,
        last_seq=last_seq,
        count=len(balls),
        balls=balls,
    )
