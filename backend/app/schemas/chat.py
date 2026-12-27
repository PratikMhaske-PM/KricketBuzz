import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ChatCreateRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=400)


class ChatMessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    match_id: str
    user_id: uuid.UUID
    username: str
    message: str
    moderation_source: str
    created_at: datetime
