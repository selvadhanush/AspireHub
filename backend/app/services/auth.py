from datetime import datetime, timedelta, timezone

import jwt
from passlib.context import CryptContext

from app import config
from app.exceptions import InvalidTokenError, TokenExpiredError

_pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    return _pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return _pwd_context.verify(plain_password, hashed_password)


def _create_token(user_id: int, token_type: str, expire: datetime) -> str:
    payload = {"sub": str(user_id), "type": token_type, "exp": expire}
    return jwt.encode(payload, config.JWT_SECRET_KEY, algorithm=config.JWT_ALGORITHM)


def create_access_token(user_id: int, expires_minutes: int = config.JWT_EXPIRE_MINUTES) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=expires_minutes)
    return _create_token(user_id, "access", expire)


def create_refresh_token(user_id: int, expires_days: int = config.JWT_REFRESH_EXPIRE_DAYS) -> str:
    expire = datetime.now(timezone.utc) + timedelta(days=expires_days)
    return _create_token(user_id, "refresh", expire)


def _decode_token(token: str, expected_type: str) -> int:
    """Returns the user id encoded in `token`'s `sub` claim, or raises a typed
    AppError so routes don't need to know about PyJWT's own exception types.
    Rejects a token of the wrong type (e.g. a refresh token presented as an
    access token to a protected route) -- otherwise the two are
    interchangeable, defeating the point of separate expiries/scopes.
    """
    try:
        payload = jwt.decode(token, config.JWT_SECRET_KEY, algorithms=[config.JWT_ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise TokenExpiredError("Session expired, please log in again.")
    except jwt.InvalidTokenError:
        raise InvalidTokenError("Invalid authentication token.")

    if payload.get("type") != expected_type:
        raise InvalidTokenError("Invalid authentication token.")

    try:
        return int(payload["sub"])
    except (KeyError, ValueError, TypeError):
        raise InvalidTokenError("Invalid authentication token.")


def decode_access_token(token: str) -> int:
    return _decode_token(token, "access")


def decode_refresh_token(token: str) -> int:
    return _decode_token(token, "refresh")
