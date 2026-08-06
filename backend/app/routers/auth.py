from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.dependencies import get_current_user, get_db
from app.exceptions import InvalidCredentialsError, UserAlreadyExistsError
from app.models.user import User
from app.repositories import user_repo
from app.schemas.auth import (
    LoginRequest,
    RefreshRequest,
    RefreshResponse,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)
from app.services.auth import (
    create_access_token,
    create_refresh_token,
    decode_refresh_token,
    hash_password,
    verify_password,
)

router = APIRouter(prefix="/auth")


@router.post("/register", response_model=TokenResponse, status_code=201)
def register(request: RegisterRequest, db: Session = Depends(get_db)):
    if user_repo.get_by_email(db, request.email) is not None:
        raise UserAlreadyExistsError(f"An account with email {request.email} already exists.")

    user = user_repo.create(db, email=request.email, hashed_password=hash_password(request.password))
    return TokenResponse(access_token=create_access_token(user.id), refresh_token=create_refresh_token(user.id))


@router.post("/login", response_model=TokenResponse)
def login(request: LoginRequest, db: Session = Depends(get_db)):
    user = user_repo.get_by_email(db, request.email)
    if user is None or not verify_password(request.password, user.hashed_password):
        raise InvalidCredentialsError("Incorrect email or password.")

    return TokenResponse(access_token=create_access_token(user.id), refresh_token=create_refresh_token(user.id))


@router.post("/refresh", response_model=RefreshResponse)
def refresh(request: RefreshRequest, db: Session = Depends(get_db)):
    # Stateless JWT refresh -- no server-side revocation list, so a leaked
    # refresh token stays valid until it expires. Accepted limitation at
    # this scope (documented, not "fixed"); a revocation list would need
    # its own persisted store.
    user_id = decode_refresh_token(request.refresh_token)
    if user_repo.get_by_id(db, user_id) is None:
        raise InvalidCredentialsError("User for this token no longer exists.")

    return RefreshResponse(access_token=create_access_token(user_id))


@router.get("/me", response_model=UserResponse)
def me(current_user: User = Depends(get_current_user)):
    return current_user
