import json

from sqlalchemy.orm import Session

from app.db import SessionLocal
from app.exceptions import NotFoundError
from app.models.chat import ChatMessage, ChatSession


def create_session(db: Session, user_id: int, module: str, title: str | None = None) -> ChatSession:
    session = ChatSession(user_id=user_id, module=module, title=title)
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


def get_or_create_session(db: Session, user_id: int, module: str, session_id: int | None) -> ChatSession:
    if session_id is not None:
        return get_session_owned(db, user_id, session_id)
    return create_session(db, user_id, module)


def append_message(
    db: Session,
    session_id: int,
    role: str,
    content: str,
    sources: list[dict] | None = None,
) -> ChatMessage:
    message = ChatMessage(
        session_id=session_id,
        role=role,
        content=content,
        sources_json=json.dumps(sources) if sources else None,
    )
    db.add(message)
    db.commit()
    db.refresh(message)
    return message


def get_sessions(db: Session, user_id: int, module: str | None = None) -> list[ChatSession]:
    query = db.query(ChatSession).filter(ChatSession.user_id == user_id)
    if module is not None:
        query = query.filter(ChatSession.module == module)
    return query.order_by(ChatSession.created_at.desc()).all()


def get_session_owned(db: Session, user_id: int, session_id: int) -> ChatSession:
    # Every lookup filters by user_id -- this is the actual isolation
    # boundary for chat history, mirroring document_repo.get_owned.
    session = (
        db.query(ChatSession)
        .filter(ChatSession.id == session_id, ChatSession.user_id == user_id)
        .first()
    )
    if session is None:
        raise NotFoundError(f"Chat session {session_id} not found.")
    return session


def get_session_messages(db: Session, session_id: int) -> list[ChatMessage]:
    return (
        db.query(ChatMessage)
        .filter(ChatMessage.session_id == session_id)
        .order_by(ChatMessage.created_at.asc())
        .all()
    )


def append_exchange(
    session_id: int,
    user_content: str | None,
    assistant_content: str,
    sources: list[dict] | None = None,
) -> None:
    """Persists a user+assistant turn using its own DB session, rather than
    a request-scoped one from Depends(get_db). Needed for streaming routes:
    a StreamingResponse's body generator runs *after* the endpoint function
    returns, by which point FastAPI has already torn down the request's
    yield-based dependencies (including the injected db session) -- so
    reusing that session here would operate on an already-closed
    connection. This gets its own, called via asyncio.to_thread since it's
    a blocking SQLAlchemy call.
    """
    db = SessionLocal()
    try:
        if user_content:
            append_message(db, session_id, "user", user_content)
        append_message(db, session_id, "assistant", assistant_content, sources=sources)
    finally:
        db.close()


def delete_session(db: Session, user_id: int, session_id: int) -> None:
    session = get_session_owned(db, user_id, session_id)
    db.query(ChatMessage).filter(ChatMessage.session_id == session.id).delete()
    db.delete(session)
    db.commit()
