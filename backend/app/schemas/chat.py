from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.schemas.learning import SourceRef


class ChatSessionSummary(BaseModel):
    id: int
    module: str
    title: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ChatMessageOut(BaseModel):
    role: str
    content: str
    sources: list[SourceRef] = []
    created_at: datetime


class ChatSessionDetail(ChatSessionSummary):
    messages: list[ChatMessageOut]
