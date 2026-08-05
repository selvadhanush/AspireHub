import json

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.dependencies import get_current_user, get_db
from app.models.user import User
from app.schemas.chat import ChatMessageOut, ChatSessionDetail, ChatSessionSummary
from app.services import chat_history

router = APIRouter(prefix="/sessions")


@router.get("", response_model=list[ChatSessionSummary])
def list_sessions(
    module: str | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return chat_history.get_sessions(db, current_user.id, module=module)


@router.get("/{session_id}", response_model=ChatSessionDetail)
def get_session(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session = chat_history.get_session_owned(db, current_user.id, session_id)
    messages = chat_history.get_session_messages(db, session.id)
    return ChatSessionDetail(
        id=session.id,
        module=session.module,
        title=session.title,
        created_at=session.created_at,
        messages=[
            ChatMessageOut(
                role=m.role,
                content=m.content,
                sources=json.loads(m.sources_json) if m.sources_json else [],
                created_at=m.created_at,
            )
            for m in messages
        ],
    )


@router.delete("/{session_id}", status_code=204)
def delete_session(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    chat_history.delete_session(db, current_user.id, session_id)
