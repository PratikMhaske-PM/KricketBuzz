from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
from app.schemas.chat import ChatCreateRequest, ChatMessageOut
from app.services.chat_service import get_recent_chat_messages, post_chat_message

router = APIRouter(prefix="/api/matches", tags=["Chat"])


@router.get("/{match_id}/chat", response_model=list[ChatMessageOut])
async def list_chat(
    match_id: str,
    db: Annotated[AsyncSession, Depends(get_db)],
    limit: int = Query(default=60, ge=1, le=200),
) -> list[ChatMessageOut]:
    return await get_recent_chat_messages(db, match_id, limit=limit)


@router.post(
    "/{match_id}/chat",
    response_model=ChatMessageOut,
    status_code=status.HTTP_201_CREATED,
)
async def send_chat(
    match_id: str,
    payload: ChatCreateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ChatMessageOut:
    return await post_chat_message(db, match_id, current_user, payload.message)
