import uuid

from pydantic import BaseModel, field_validator


class SourceRef(BaseModel):
    filename: str
    page_number: int | None = None


def _validate_document_ids(value: list[str] | None) -> list[str] | None:
    if value is None:
        return value
    for document_id in value:
        try:
            uuid.UUID(document_id)
        except ValueError:
            raise ValueError(f"'{document_id}' is not a valid document id")
    return value


class AskRequest(BaseModel):
    prompt: str
    document_ids: list[str] | None = None
    # Continues an existing chat_sessions row when set; a new session is
    # created otherwise. The response is a streamed plain-text body (see
    # routers/learning.py's SOURCES_SENTINEL), not a JSON envelope -- the
    # session id comes back via the X-Session-Id response header instead.
    session_id: int | None = None

    @field_validator("document_ids")
    @classmethod
    def document_ids_are_uuids(cls, value):
        return _validate_document_ids(value)


class UploadResponse(BaseModel):
    message: str
    document_id: str
    filename: str
    chunks_created: int


class DocumentInfo(BaseModel):
    document_id: str
    filename: str
