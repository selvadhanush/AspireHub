from pydantic import BaseModel


class SourceRef(BaseModel):
    filename: str
    page_number: int | None = None


class AskRequest(BaseModel):
    prompt: str
    document_ids: list[str] | None = None


class AskResponse(BaseModel):
    response: str
    sources: list[SourceRef]


class UploadResponse(BaseModel):
    message: str
    document_id: str
    filename: str
    chunks_created: int


class DocumentInfo(BaseModel):
    document_id: str
    filename: str
