from pydantic import BaseModel


class SourceRef(BaseModel):
    filename: str
    page_number: int | None = None


class AskRequest(BaseModel):
    prompt: str
    document_ids: list[str] | None = None
    # Continues an existing chat_sessions row when set; a new session is
    # created otherwise. The response is a streamed plain-text body (see
    # routers/learning.py's SOURCES_SENTINEL), not a JSON envelope -- the
    # session id comes back via the X-Session-Id response header instead.
    session_id: int | None = None


class UploadResponse(BaseModel):
    message: str
    document_id: str
    filename: str
    chunks_created: int


class DocumentInfo(BaseModel):
    document_id: str
    filename: str
