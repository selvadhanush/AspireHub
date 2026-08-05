from collections.abc import Generator
from dataclasses import dataclass

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app import config
from app.db import SessionLocal
from app.exceptions import InvalidTokenError, LLMConfigError
from app.models.user import User
from app.repositories import user_repo
from app.repositories.vector_store import VectorStoreRepository
from app.services.auth import decode_access_token


@dataclass(frozen=True)
class Settings:
    groq_api_key: str | None
    chroma_persist_dir: str
    embedding_model: str
    llm_model: str


def get_settings() -> Settings:
    return Settings(
        groq_api_key=config.GROQ_API_KEY,
        chroma_persist_dir=config.CHROMA_PERSIST_DIR,
        embedding_model=config.EMBEDDING_MODEL,
        llm_model=config.LLM_MODEL,
    )


# Module-level singleton: the embedding model + Chroma handle are expensive
# to construct, so build them once and reuse across requests instead of the
# pre-refactor pattern of re-instantiating them on every /upload and /ask call.
_vector_store_repo: VectorStoreRepository | None = None


def get_vector_store_repo() -> VectorStoreRepository:
    global _vector_store_repo
    if _vector_store_repo is None:
        _vector_store_repo = VectorStoreRepository()
    return _vector_store_repo


def require_groq_api_key() -> str:
    if not config.GROQ_API_KEY:
        raise LLMConfigError("GROQ_API_KEY is not configured.")
    return config.GROQ_API_KEY


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


_bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    # HTTPBearer (not OAuth2PasswordBearer) since /auth/login takes JSON,
    # not an OAuth2 form-encoded body.
    if credentials is None:
        raise InvalidTokenError("Missing authentication token.")
    user_id = decode_access_token(credentials.credentials)
    user = user_repo.get_by_id(db, user_id)
    if user is None:
        raise InvalidTokenError("User for this token no longer exists.")
    return user
