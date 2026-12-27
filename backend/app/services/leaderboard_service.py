import json
import logging
from datetime import datetime, timezone

from sqlalchemy import case, desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.redis import redis_manager
from app.models.prediction import Prediction, PredictionStatus
from app.models.user import User
from app.schemas.prediction import LeaderboardEntryOut, LeaderboardResponse

logger = logging.getLogger(__name__)

CACHE_TTL_SECONDS = 5


async def get_match_leaderboard(
    db: AsyncSession,
    match_id: str,
    limit: int = 50,
    use_cache: bool = True,
) -> LeaderboardResponse:
    cache_key = f"krikbuzz:leaderboard:{match_id}"
    if use_cache:
        try:
            client = await redis_manager.connect()
            cached = await client.get(cache_key)
            if cached:
                return LeaderboardResponse.model_validate(json.loads(cached))
        except Exception as exc:
            logger.debug("Leaderboard cache read failed: %s", exc)

    points_expr = func.coalesce(func.sum(Prediction.points_awarded), 0).label("points")
    exact_expr = func.coalesce(
        func.sum(case((Prediction.points_awarded == 10, 1), else_=0)),
        0,
    ).label("exact_hits")
    adjacent_expr = func.coalesce(
        func.sum(case((Prediction.points_awarded == 3, 1), else_=0)),
        0,
    ).label("adjacent_hits")
    total_expr = func.count(Prediction.id).label("total_predictions")
    settled_expr = func.coalesce(
        func.sum(case((Prediction.status == PredictionStatus.SETTLED, 1), else_=0)),
        0,
    ).label("settled_predictions")

    stmt = (
        select(
            User.id.label("user_id"),
            User.username.label("username"),
            points_expr,
            exact_expr,
            adjacent_expr,
            total_expr,
            settled_expr,
        )
        .join(Prediction, Prediction.user_id == User.id)
        .where(Prediction.match_id == match_id)
        .group_by(User.id, User.username)
        .order_by(desc("points"), desc("exact_hits"), desc("adjacent_hits"), User.username.asc())
        .limit(limit)
    )
    rows = (await db.execute(stmt)).all()

    entries = [
        LeaderboardEntryOut(
            rank=idx + 1,
            user_id=row.user_id,
            username=row.username,
            points=int(row.points),
            exact_hits=int(row.exact_hits),
            adjacent_hits=int(row.adjacent_hits),
            total_predictions=int(row.total_predictions),
            settled_predictions=int(row.settled_predictions),
        )
        for idx, row in enumerate(rows)
    ]

    response = LeaderboardResponse(
        match_id=match_id,
        updated_at=datetime.now(timezone.utc),
        entries=entries,
    )

    if use_cache:
        try:
            client = await redis_manager.connect()
            await client.setex(cache_key, CACHE_TTL_SECONDS, response.model_dump_json())
        except Exception as exc:
            logger.debug("Leaderboard cache write failed: %s", exc)

    return response
