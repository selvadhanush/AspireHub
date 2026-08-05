from dataclasses import dataclass

from app import config
from app.exceptions import LLMConfigError
from app.repositories.vector_store import VectorStoreRepository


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
