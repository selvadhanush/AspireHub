from pydantic import BaseModel

from app.schemas.learning import SourceRef


class DesignRequest(BaseModel):
    prompt: str
    document_ids: list[str] | None = None


class DesignResponse(BaseModel):
    response: str
    sources: list[SourceRef]


class Message(BaseModel):
    role: str
    content: str


class InterviewRequest(BaseModel):
    messages: list[Message]
