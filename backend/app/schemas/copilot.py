from pydantic import BaseModel, field_validator

from app.schemas.learning import _validate_document_ids


class DesignRequest(BaseModel):
    prompt: str
    document_ids: list[str] | None = None
    # See AskRequest -- the response is a streamed plain-text body, session
    # id via the X-Session-Id header, not a JSON envelope.
    session_id: int | None = None

    @field_validator("document_ids")
    @classmethod
    def document_ids_are_uuids(cls, value):
        return _validate_document_ids(value)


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
