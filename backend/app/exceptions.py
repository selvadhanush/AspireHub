from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse


class AppError(Exception):
    """Base class for typed application errors.

    Replaces the previous pattern of routers doing
    `except Exception as e: raise HTTPException(500, str(e))` individually.
    Subclasses set `status_code`; the message becomes the response's
    `detail`, matching the shape FastAPI's own HTTPException produced.
    """

    status_code: int = 500

    def __init__(self, message: str):
        self.message = message
        super().__init__(message)


class LLMConfigError(AppError):
    """Raised when the Groq API key is missing/misconfigured."""

    status_code = 500


class LLMCallError(AppError):
    """Raised when a call to the Groq API fails."""

    status_code = 500


class DocumentProcessingError(AppError):
    """Raised when PDF extraction/chunking/embedding fails on /upload."""

    status_code = 500


class EmbeddingError(AppError):
    """Raised when generating or storing embeddings fails."""

    status_code = 500


class AuthError(AppError):
    """Base class for authentication failures."""

    status_code = 401


class InvalidCredentialsError(AuthError):
    """Raised on /auth/login when the email/password pair doesn't match."""

    status_code = 401


class TokenExpiredError(AuthError):
    """Raised when a JWT's exp claim has passed."""

    status_code = 401


class InvalidTokenError(AuthError):
    """Raised when a JWT is malformed, has a bad signature, or is missing entirely."""

    status_code = 401


class UserAlreadyExistsError(AppError):
    """Raised on /auth/register when the email is already taken."""

    status_code = 409


class NotFoundError(AppError):
    """Raised for both "doesn't exist" and "exists but isn't yours" cases --
    deliberately not split into a separate ForbiddenError, so a non-owner
    can't use the response to distinguish the two.
    """

    status_code = 404


class PayloadTooLargeError(AppError):
    """Raised on /upload when the file exceeds MAX_UPLOAD_MB."""

    status_code = 413


async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.message})


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, app_error_handler)
