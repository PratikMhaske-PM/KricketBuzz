from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
from app.schemas.prediction import PredictionCreateRequest, PredictionOut
from app.services.prediction_service import (
    create_prediction,
    get_user_predictions_for_match,
)

router = APIRouter(prefix="/api/matches", tags=["Predictions"])


@router.post(
    "/{match_id}/predictions",
    response_model=PredictionOut,
    status_code=status.HTTP_201_CREATED,
)
async def submit_prediction(
    match_id: str,
    payload: PredictionCreateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> PredictionOut:
    prediction = await create_prediction(db, current_user, match_id, payload)
    return PredictionOut.model_validate(prediction)


@router.get("/{match_id}/predictions/me", response_model=list[PredictionOut])
async def my_predictions(
    match_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[PredictionOut]:
    predictions = await get_user_predictions_for_match(db, current_user.id, match_id)
    return [PredictionOut.model_validate(p) for p in predictions]
