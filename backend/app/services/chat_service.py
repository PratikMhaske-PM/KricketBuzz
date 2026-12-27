import logging

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.redis import redis_manager
from app.models.chat import ChatMessage
from app.models.match import Match
from app.models.user import User
from app.schemas.chat import ChatMessageOut
from app.services.moderation_service import enforce_chat_rate_limit, moderate_message_or_raise

logger = logging.getLogger(__name__)


async def post_chat_message(
    db: AsyncSession,
    match_id: str,
    user: User,
    raw_message: str,
) -> ChatMessageOut:
    cleaned = raw_message.strip()
    if not cleaned:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Message cannot be empty.",
        )

    match_res = await db.execute(select(Match.id).where(Match.id == match_id))
    if match_res.scalar_one_or_none() is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Match '{match_id}' not found.",
        )

    # Distributed Redis rate limit (5 msgs / 10 sec / user)
    await enforce_chat_rate_limit(user.id)

    # Gemini moderation (with deterministic fallback) -> HTTP 422 if blocked
    moderation_source = await moderate_message_or_raise(cleaned)

    chat_msg = ChatMessage(
        match_id=match_id,
        user_id=user.id,
        username=user.username,
        message=cleaned,
        moderation_source=moderation_source,
    )
    db.add(chat_msg)
    await db.commit()
    await db.refresh(chat_msg)

    out = ChatMessageOut.model_validate(chat_msg)
    event_payload = {"type": "chat", **out.model_dump(mode="json")}

    try:
        await redis_manager.publish_event(match_id, event_payload)
    except Exception as exc:
        logger.warning("Failed to publish chat message event to Redis: %s", exc)

    return out


async def get_recent_chat_messages(
    db: AsyncSession,
    match_id: str,
    limit: int = 60,
) -> list[ChatMessageOut]:
    res = await db.execute(
        select(ChatMessage)
        .where(ChatMessage.match_id == match_id)
        .order_by(ChatMessage.created_at.desc())
        .limit(limit)
    )
    messages = list(res.scalars().all())
    messages.reverse()
    return [ChatMessageOut.model_validate(m) for m in messages]
