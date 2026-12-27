import logging
import uuid
from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.redis import redis_manager
from app.models.ball import Ball
from app.models.innings import Innings
from app.models.match import Match
from app.models.prediction import Prediction, PredictionStatus
from app.models.user import User
from app.schemas.prediction import PredictionCreateRequest
from app.services.scoring_service import is_over_locked, runs_to_bucket, score_prediction

logger = logging.getLogger(__name__)


async def create_prediction(
    db: AsyncSession,
    user: User,
    match_id: str,
    payload: PredictionCreateRequest,
) -> Prediction:
    """
    Create a single over prediction for the current user inside a DB transaction.
    Enforces:
    - Match exists
    - Over is within match format
    - Over has NOT started yet (locked at the beginning of the relevant over)
    - One prediction per user per innings and over (DB unique constraint + 409)
    """
    stmt = select(Match).where(Match.id == match_id)
    if db.get_bind().dialect.name == "postgresql":
        stmt = stmt.with_for_update()

    match_res = await db.execute(stmt)
    match = match_res.scalar_one_or_none()
    if match is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Match '{match_id}' not found.",
        )

    if payload.over_number < 1 or payload.over_number > match.overs_per_innings:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Over number must be between 1 and {match.overs_per_innings}.",
        )

    inn_res = await db.execute(
        select(Innings).where(
            Innings.match_id == match.id,
            Innings.cycle_number == match.cycle_number,
            Innings.innings_number == match.current_innings,
        )
    )
    current_innings = inn_res.scalar_one_or_none()
    current_legal_balls = current_innings.legal_balls if current_innings else 0

    if is_over_locked(
        prediction_innings=payload.innings_number,
        prediction_over=payload.over_number,
        current_innings=match.current_innings,
        current_innings_legal_balls=current_legal_balls,
        match_status=match.status.value,
    ):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"Predictions for Innings {payload.innings_number}, Over {payload.over_number} "
                "are locked because that over has already started or completed."
            ),
        )

    prediction = Prediction(
        user_id=user.id,
        match_id=match.id,
        cycle_number=match.cycle_number,
        innings_number=payload.innings_number,
        over_number=payload.over_number,
        bucket=payload.bucket,
        status=PredictionStatus.PENDING,
    )
    db.add(prediction)
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"You already submitted a prediction for Innings {payload.innings_number}, "
                f"Over {payload.over_number}."
            ),
        ) from exc

    await db.refresh(prediction)
    return prediction


async def get_user_predictions_for_match(
    db: AsyncSession,
    user_id: uuid.UUID,
    match_id: str,
) -> list[Prediction]:
    match_res = await db.execute(select(Match).where(Match.id == match_id))
    match = match_res.scalar_one_or_none()
    if match is None:
        return []

    res = await db.execute(
        select(Prediction)
        .where(
            Prediction.user_id == user_id,
            Prediction.match_id == match_id,
            Prediction.cycle_number == match.cycle_number,
        )
        .order_by(Prediction.innings_number.asc(), Prediction.over_number.asc())
    )
    return list(res.scalars().all())


async def settle_over_predictions(
    db: AsyncSession,
    *,
    match_id: str,
    cycle_number: int,
    innings_number: int,
    over_number: int,
) -> int:
    """
    Settle all pending predictions for a completed over inside the caller's transaction.
    Returns number of settled predictions.
    """
    runs_res = await db.execute(
        select(func.coalesce(func.sum(Ball.runs_total), 0)).where(
            Ball.match_id == match_id,
            Ball.cycle_number == cycle_number,
            Ball.innings_number == innings_number,
            Ball.over_number == over_number,
        )
    )
    actual_runs = int(runs_res.scalar_one() or 0)
    actual_bucket = runs_to_bucket(actual_runs)

    pending_res = await db.execute(
        select(Prediction).where(
            Prediction.match_id == match_id,
            Prediction.cycle_number == cycle_number,
            Prediction.innings_number == innings_number,
            Prediction.over_number == over_number,
            Prediction.status == PredictionStatus.PENDING,
        )
    )
    pending = list(pending_res.scalars().all())
    if not pending:
        return 0

    now = datetime.now(timezone.utc)
    points_by_user: dict[uuid.UUID, int] = {}

    for pred in pending:
        pts = score_prediction(pred.bucket, actual_bucket)
        pred.actual_runs = actual_runs
        pred.actual_bucket = actual_bucket
        pred.points_awarded = pts
        pred.status = PredictionStatus.SETTLED
        pred.settled_at = now
        if pts > 0:
            points_by_user[pred.user_id] = points_by_user.get(pred.user_id, 0) + pts

    for uid, pts in points_by_user.items():
        user_res = await db.execute(select(User).where(User.id == uid))
        user_obj = user_res.scalar_one_or_none()
        if user_obj is not None:
            user_obj.total_points += pts

    # Best-effort invalidate leaderboard cache after commit happens in caller
    try:
        client = await redis_manager.connect()
        await client.delete(f"krikbuzz:leaderboard:{match_id}")
    except Exception as exc:
        logger.debug("Leaderboard cache invalidation skipped: %s", exc)

    return len(pending)
