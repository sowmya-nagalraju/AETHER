
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import (
    AuthContext,
    get_current_auth_context,
    get_current_user,
)
from app.api.dependencies.rate_limit import get_client_identifier
from app.core.config import settings
from app.db.database import get_db
from app.models.user import User
from app.schemas.auth import UserLogin, UserRegister, UserResponse
from app.services.auth_service import (
    EmailAlreadyRegisteredError,
    InvalidCredentialsError,
    authenticate_user,
    register_user,
)
from app.services.rate_limit_service import (
    RateLimitExceededError,
    enforce_login_rate_limit,
    enforce_registration_rate_limit,
)


router = APIRouter(
    prefix="/api/auth",
    tags=["Authentication"],
)


def _raise_rate_limit_error(error: RateLimitExceededError) -> None:
    raise HTTPException(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        detail="Too many requests. Please try again later.",
        headers={"Retry-After": str(error.retry_after)},
    ) from None


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def register(
    user_data: UserRegister,
    db: Session = Depends(get_db),
    client_identifier: str = Depends(get_client_identifier),
):
    try:
        enforce_registration_rate_limit(client_identifier)
    except RateLimitExceededError as error:
        _raise_rate_limit_error(error)

    try:
        user = register_user(db, user_data)

    except EmailAlreadyRegisteredError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        ) from None

    return user


@router.post(
    "/login",
    response_model=UserResponse,
)
def login(
    login_data: UserLogin,
    response: Response,
    db: Session = Depends(get_db),
    client_identifier: str = Depends(get_client_identifier),
):
    normalized_email = str(login_data.email).strip().lower()

    try:
        enforce_login_rate_limit(
            client_identifier,
            normalized_email,
        )
    except RateLimitExceededError as error:
        _raise_rate_limit_error(error)

    try:
        user, access_token = authenticate_user(
            db,
            login_data,
        )

    except InvalidCredentialsError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        ) from None

    response.set_cookie(
        key=settings.AUTH_COOKIE_NAME,
        value=access_token,
        httponly=True,
        secure=settings.AUTH_COOKIE_SECURE,
        samesite=settings.AUTH_COOKIE_SAMESITE,
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        path="/",
    )

    return user


@router.post(
    "/logout",
)
def logout(
    response: Response,
    auth_context: AuthContext = Depends(get_current_auth_context),
    db: Session = Depends(get_db),
):
    auth_context.auth_session.revoked_at = datetime.now(timezone.utc)

    db.commit()

    response.delete_cookie(
        key=settings.AUTH_COOKIE_NAME,
        path="/",
        secure=settings.AUTH_COOKIE_SECURE,
        httponly=True,
        samesite=settings.AUTH_COOKIE_SAMESITE,
    )

    return {
        "message": "Successfully logged out.",
    }


@router.get(
    "/me",
    response_model=UserResponse,
)
def get_authenticated_user(
    current_user: User = Depends(get_current_user),
):
    return current_user
