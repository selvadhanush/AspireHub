from pydantic import BaseModel


class SourceRef(BaseModel):
    filename: str
    page_number: int | None = None


class AskRequest(BaseModel):
    prompt: str
    document_ids: list[str] | None = None
    # Continues an existing chat_sessions row when set; a new session is
    # created (and its id returned) when omitted.
    session_id: int | None = None


class AskResponse(BaseModel):
    response: str
    sources: list[SourceRef]
    session_id: int


class UploadResponse(BaseModel):
    message: str
    document_id: str
    filename: str
    chunks_created: int


class DocumentInfo(BaseModel):
    document_id: str
    filename: str
