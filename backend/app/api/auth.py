
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.dependencies import get_current_user
from app.core.rate_limiter import (
    RateLimiterUnavailableError,
    consume_rate_limit,
    make_rate_limit_key,
    reset_rate_limit,
)
from app.core.security import create_access_token
from app.database.connection import get_db
from app.models import User
from app.schemas.auth import (
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)
from app.services.auth_service import (
    EmailAlreadyRegisteredError,
    authenticate_user,
    normalize_email,
    register_user,
)


router = APIRouter(prefix="/auth", tags=["Authentication"])

RATE_LIMIT_WINDOW_SECONDS = 15 * 60
LOGIN_RATE_LIMIT = 5
LOGIN_IP_RATE_LIMIT = 60
REGISTER_RATE_LIMIT = 5


def _get_client_ip(request: Request) -> str:
    """Return the direct client IP, without trusting forwarded headers."""

    if request.client is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to determine client address.",
        )

    return request.client.host


def _enforce_rate_limit(key: str, limit: int) -> None:
    """Consume a rate-limit request or raise the appropriate HTTP error."""

    try:
        result = consume_rate_limit(
            key=key,
            limit=limit,
            window_seconds=RATE_LIMIT_WINDOW_SECONDS,
        )
    except RateLimiterUnavailableError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication service temporarily unavailable.",
        ) from None

    if not result.allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many attempts. Please try again later.",
            headers={"Retry-After": str(result.retry_after)},
        )


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def register(
    request: RegisterRequest,
    http_request: Request,
    db: Session = Depends(get_db),
):
    """Register a new user account with IP-based rate limiting."""

    client_ip = _get_client_ip(http_request)

    rate_limit_key = make_rate_limit_key(
        "register",
        client_ip,
    )

    _enforce_rate_limit(
        key=rate_limit_key,
        limit=REGISTER_RATE_LIMIT,
    )

    try:
        user = register_user(
            db=db,
            email=str(request.email),
            password=request.password,
        )

    except EmailAlreadyRegisteredError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        ) from None

    return user



@router.post(
    "/login",
    response_model=TokenResponse,
)
def login(
    request: LoginRequest,
    http_request: Request,
    db: Session = Depends(get_db),
):
    """Authenticate with per-account and IP-wide rate limiting."""

    client_ip = _get_client_ip(http_request)
    normalized_email = normalize_email(str(request.email))

    # Layer 1: Limit all login attempts from this IP.
    ip_rate_limit_key = make_rate_limit_key(
        "login-ip",
        client_ip,
    )

    _enforce_rate_limit(
        key=ip_rate_limit_key,
        limit=LOGIN_IP_RATE_LIMIT,
    )

    # Layer 2: Limit attempts for this specific IP/email pair.
    account_rate_limit_key = make_rate_limit_key(
        "login",
        client_ip,
        normalized_email,
    )

    _enforce_rate_limit(
        key=account_rate_limit_key,
        limit=LOGIN_RATE_LIMIT,
    )

    user = authenticate_user(
        db=db,
        email=normalized_email,
        password=request.password,
    )

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # A successful login resets only the account-specific counter.
    # The IP-wide counter must remain active.
    try:
        reset_rate_limit(account_rate_limit_key)
    except RateLimiterUnavailableError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication service temporarily unavailable.",
        ) from None

    settings = get_settings()
    expires_in = settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60

    access_token = create_access_token(
        subject=str(user.id),
        expires_delta=timedelta(
            minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
        ),
    )

    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        expires_in=expires_in,
    )


@router.get(
    "/me",
    response_model=UserResponse,
)
def get_me(
    current_user: User = Depends(get_current_user),
):
    """Return the currently authenticated user's information."""

    return current_user
