from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.ask import AskRequest, AskResponse
from app.services.match_service import answer_match_question

router = APIRouter(prefix="/api/matches", tags=["Ask the Match"])


@router.post("/{match_id}/ask", response_model=AskResponse)
async def ask_match(
    match_id: str,
    payload: AskRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> AskResponse:
    answer = await answer_match_question(db, match_id, payload.question)
    return AskResponse(answer=answer)
