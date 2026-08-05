from datetime import datetime, timedelta, timezone

import jwt
from passlib.context import CryptContext

from app import config
from app.exceptions import InvalidTokenError, TokenExpiredError

_pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24  # 1 day; hardening/rotation lands in security/isolation-and-hardening


def hash_password(password: str) -> str:
    return _pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return _pwd_context.verify(plain_password, hashed_password)


def create_access_token(user_id: int, expires_minutes: int = ACCESS_TOKEN_EXPIRE_MINUTES) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=expires_minutes)
    payload = {"sub": str(user_id), "exp": expire}
    return jwt.encode(payload, config.JWT_SECRET_KEY, algorithm=config.JWT_ALGORITHM)


def decode_access_token(token: str) -> int:
    """Returns the user id encoded in `token`'s `sub` claim, or raises a typed
    AppError so routes don't need to know about PyJWT's own exception types.
    """
    try:
        payload = jwt.decode(token, config.JWT_SECRET_KEY, algorithms=[config.JWT_ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise TokenExpiredError("Session expired, please log in again.")
    except jwt.InvalidTokenError:
        raise InvalidTokenError("Invalid authentication token.")

    try:
        return int(payload["sub"])
    except (KeyError, ValueError, TypeError):
        raise InvalidTokenError("Invalid authentication token.")
