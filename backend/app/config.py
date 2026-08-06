import logging
import os

from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger("aspirehub")

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
CHROMA_PERSIST_DIR = "./chroma_db"
EMBEDDING_MODEL = "all-MiniLM-L6-v2"
LLM_MODEL = "llama-3.1-8b-instant"

# "development" (the default) is the only mode that tolerates an unset
# JWT_SECRET_KEY -- anything else (e.g. ENVIRONMENT=production) fails fast at
# import time instead of silently running with a known, publicly-committed
# secret. Local/Docker dev is unaffected; a shared/deployed run must set both
# ENVIRONMENT and JWT_SECRET_KEY explicitly.
ENVIRONMENT = os.getenv("ENVIRONMENT", "development")
_DEV_JWT_SECRET_KEY = "dev-only-insecure-secret-change-me"

JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")
if not JWT_SECRET_KEY:
    if ENVIRONMENT != "development":
        raise RuntimeError(
            "JWT_SECRET_KEY must be set when ENVIRONMENT is not 'development'. "
            "Refusing to start with no secret (or the insecure dev default) outside local dev."
        )
    logger.warning(
        "JWT_SECRET_KEY is not set; falling back to an insecure dev-only default. "
        "This is fine for local dev, never for a shared/deployed run."
    )
    JWT_SECRET_KEY = _DEV_JWT_SECRET_KEY

JWT_ALGORITHM = "HS256"
JWT_EXPIRE_MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES", "1440"))  # 1 day
JWT_REFRESH_EXPIRE_DAYS = int(os.getenv("JWT_REFRESH_EXPIRE_DAYS", "30"))

# Comma-separated; defaults to the local Vite dev server + the Docker Compose
# frontend origin. Replaces the previous allow_origins=["*"], which is
# spec-invalid anyway combined with allow_credentials=True.
ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.getenv("ALLOWED_ORIGINS", "http://localhost:5173,http://localhost:3000").split(",")
    if origin.strip()
]

MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "10"))
RATE_LIMIT_UPLOAD = os.getenv("RATE_LIMIT_UPLOAD", "10/minute")
RATE_LIMIT_LLM = os.getenv("RATE_LIMIT_LLM", "20/minute")
MAX_INTERVIEW_HISTORY = int(os.getenv("MAX_INTERVIEW_HISTORY", "20"))
