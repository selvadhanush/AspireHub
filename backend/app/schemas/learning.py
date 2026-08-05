from pydantic import BaseModel


class AskRequest(BaseModel):
    prompt: str


class UploadResponse(BaseModel):
    message: str
    filename: str
    chunks_created: int
