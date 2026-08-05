from collections.abc import Generator
from dataclasses import dataclass

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from groq import AsyncGroq
from sqlalchemy.orm import Session

from app import config
from app.db import SessionLocal
from app.exceptions import InvalidTokenError, LLMConfigError
from app.models.user import User
from app.repositories import user_repo
from app.repositories.vector_store import VectorStoreRepository
from app.services.auth import decode_access_token
from app.services.cache import RetrievalCache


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


# The embedding model / Chroma handle, Groq client, and retrieval cache are
# expensive-or-stateful singletons, built once in main.py's lifespan and
# hung off app.state instead of the pre-refactor pattern of re-instantiating
# them per request. Each getter below also lazily builds-and-caches onto
# app.state if lifespan hasn't run (e.g. a TestClient() used without the
# `with` context manager) -- defensive, not the primary path.


def get_vector_store_repo(request: Request) -> VectorStoreRepository:
    if not hasattr(request.app.state, "vector_store_repo"):
        request.app.state.vector_store_repo = VectorStoreRepository()
    return request.app.state.vector_store_repo


def get_groq_client(request: Request) -> AsyncGroq | None:
    if not hasattr(request.app.state, "groq_client"):
        request.app.state.groq_client = AsyncGroq(api_key=config.GROQ_API_KEY) if config.GROQ_API_KEY else None
    return request.app.state.groq_client


def get_retrieval_cache(request: Request) -> RetrievalCache:
    if not hasattr(request.app.state, "retrieval_cache"):
        request.app.state.retrieval_cache = RetrievalCache()
    return request.app.state.retrieval_cache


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
