from pydantic import BaseModel

from app.schemas.learning import SourceRef


class DesignRequest(BaseModel):
    prompt: str
    document_ids: list[str] | None = None
    session_id: int | None = None


class DesignResponse(BaseModel):
    response: str
    sources: list[SourceRef]
    session_id: int


class Message(BaseModel):
    role: str
    content: str


class InterviewRequest(BaseModel):
    """Client sends one new message per call; the server owns the running
    history via ChatSession/ChatMessage instead of the client resending the
    full transcript every time. Pass session_id=None to start a fresh
    interview; message="" is valid for that first call (kicks off the
    interviewer's opening question with no candidate input yet).
    """

    session_id: int | None = None
    message: str = ""


class InterviewResponse(BaseModel):
    response: str
    session_id: int
