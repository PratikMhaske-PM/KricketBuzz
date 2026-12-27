from typing import Annotated

from fastapi import APIRouter, Body, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import require_admin
from app.core.redis import redis_manager
from app.models.ball import Ball
from app.models.chat import ChatMessage
from app.models.match import Match, MatchStatus
from app.models.prediction import Prediction
from app.models.user import User
from app.schemas.match import SimulateRequest, SimulateResponse
from app.services.match_service import reset_match_cycle, simulate_single_ball
from app.websocket.manager import ws_manager

router = APIRouter(tags=["Admin"])


@router.post("/api/matches/{match_id}/simulate", response_model=SimulateResponse)
async def admin_simulate_match(
    match_id: str,
    _admin: Annotated[User, Depends(require_admin)],
    db: Annotated[AsyncSession, Depends(get_db)],
    payload: SimulateRequest | None = Body(default=None),
) -> SimulateResponse:
    """
    Protected ADMIN endpoint to control match simulation.
    Never accessible to FAN or unauthenticated users (401/403).
    """
    req = payload or SimulateRequest()
    match = (await db.execute(select(Match).where(Match.id == match_id))).scalar_one_or_none()
    if match is None:
        raise HTTPException(status_code=404, detail=f"Match '{match_id}' not found.")

    if req.action == "reset":
        reset_match = await reset_match_cycle(db, match_id, publish=True)
        return SimulateResponse(
            match_id=match_id,
            action="reset",
            generated_balls=0,
            last_seq=reset_match.last_seq,
            status=reset_match.status.value,
            message=f"Started fresh match cycle #{reset_match.cycle_number}.",
        )

    if req.action == "toggle_auto":
        new_state = req.auto_simulated if req.auto_simulated is not None else (not match.is_auto_simulated)
        match.is_auto_simulated = new_state
        await db.commit()
        await db.refresh(match)
        return SimulateResponse(
            match_id=match_id,
            action="toggle_auto",
            generated_balls=0,
            last_seq=match.last_seq,
            status=match.status.value,
            message=f"Auto-simulation {'enabled' if new_state else 'paused'} for {match_id}.",
        )

    count = 1 if req.action == "ball" else req.count
    generated = 0
    last_seq = match.last_seq
    final_status = match.status.value

    for _ in range(count):
        refreshed = (await db.execute(select(Match.status).where(Match.id == match_id))).scalar_one()
        if refreshed == MatchStatus.COMPLETED:
            final_status = MatchStatus.COMPLETED.value
            break
        ball = await simulate_single_ball(
            db,
            match_id,
            outcome=req.outcome if count == 1 else None,
            publish=True,
            enqueue_commentary=True,
        )
        generated += 1
        last_seq = ball.seq

    final_status = (await db.execute(select(Match.status).where(Match.id == match_id))).scalar_one().value
    return SimulateResponse(
        match_id=match_id,
        action=req.action,
        generated_balls=generated,
        last_seq=last_seq,
        status=final_status,
        message=f"Simulated {generated} delivery/deliveries on {match_id}.",
    )


@router.get("/api/admin/status")
async def admin_system_status(
    _admin: Annotated[User, Depends(require_admin)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict:
    users_count = int((await db.execute(select(func.count(User.id)))).scalar_one() or 0)
    matches_count = int((await db.execute(select(func.count(Match.id)))).scalar_one() or 0)
    balls_count = int((await db.execute(select(func.count(Ball.id)))).scalar_one() or 0)
    predictions_count = int((await db.execute(select(func.count(Prediction.id)))).scalar_one() or 0)
    chat_count = int((await db.execute(select(func.count(ChatMessage.id)))).scalar_one() or 0)
    redis_ok = await redis_manager.ping()

    return {
        "database": "connected",
        "redis": "connected" if redis_ok else "unavailable",
        "ws_connections": ws_manager.connection_count(),
        "counts": {
            "users": users_count,
            "matches": matches_count,
            "balls": balls_count,
            "predictions": predictions_count,
            "chat_messages": chat_count,
        },
    }
