import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from groq import AsyncGroq
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app import config
from app.db import init_db
from app.exceptions import register_exception_handlers
from app.logging import RequestLoggingMiddleware
from app.rate_limit import limiter
from app.repositories.vector_store import VectorStoreRepository
from app.routers import auth, copilot, learning, sessions
from app.services.cache import RetrievalCache

logger = logging.getLogger("aspirehub")


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()

    # Built once here (not per-request) and hung off app.state: the
    # embedding model / Chroma handle and the Groq client were already
    # module-level singletons before this, just not lifecycle-managed --
    # this makes that explicit and stops GROQ_API_KEY from being read at
    # import time (previously a silent-None-client risk instead of failing
    # fast via require_groq_api_key).
    logger.info("Loading embedding model / vector store (once, at startup)...")
    app.state.vector_store_repo = VectorStoreRepository()
    app.state.groq_client = AsyncGroq(api_key=config.GROQ_API_KEY) if config.GROQ_API_KEY else None
    app.state.retrieval_cache = RetrievalCache()
    logger.info("Startup complete.")

    yield


app = FastAPI(lifespan=lifespan)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)
app.add_middleware(RequestLoggingMiddleware)

register_exception_handlers(app)

app.include_router(learning.router)
app.include_router(copilot.router)
app.include_router(auth.router)
app.include_router(sessions.router)


@app.get("/")
def read_root():
    return {"Hello": "World"}
