from pydantic import BaseModel


class DesignRequest(BaseModel):
    prompt: str


class Message(BaseModel):
    role: str
    content: str


class InterviewRequest(BaseModel):
    messages: list[Message]
