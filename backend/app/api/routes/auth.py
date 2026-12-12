"""Authentication routes: register, login, logout, and current user."""

from fastapi import APIRouter, Depends, Header, Request, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.rate_limit import limiter
from app.core.security import create_access_token
from app.core.vault_session import vault_session_store
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import (
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)
from app.services import auth_service

router = APIRouter()


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
)
@limiter.limit(settings.AUTH_RATE_LIMIT)
def register(
    request: Request, body: RegisterRequest, db: Session = Depends(get_db),
) -> UserResponse:
    """Create a new user account.

    - Validates email format and password strength.
    - Checks for duplicate email (409 Conflict).
    - Hashes password with Argon2id before storing.
    - Never returns password_hash in the response.
    """
    user = auth_service.register_user(db, email=body.email, password=body.password)
    return UserResponse.model_validate(user)


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Login and obtain JWT",
)
@limiter.limit(settings.AUTH_RATE_LIMIT)
def login(
    request: Request, body: LoginRequest, db: Session = Depends(get_db),
) -> TokenResponse:
    """Authenticate with email and password.

    Returns a JWT access token and a vault_token on success.
    The vault_token is an opaque session identifier for vault operations
    (sent via X-Vault-Token header). It is NOT the encryption key.
    Returns a generic 401 error for invalid credentials
    (does not reveal whether the email exists).
    Rate limited per client IP (AUTH_RATE_LIMIT).
    """
    user, vault_token = auth_service.authenticate_user(
        db, email=body.email, password=body.password,
    )
    access_token = create_access_token(data={"sub": str(user.id)})
    return TokenResponse(access_token=access_token, vault_token=vault_token)


@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Logout and revoke the vault session",
)
def logout(
    current_user: User = Depends(get_current_user),
    x_vault_token: str | None = Header(
        default=None, description="Vault session token to revoke",
    ),
) -> Response:
    """Revoke the caller's vault session, wiping the vault key from server memory.

    Requires a valid Bearer JWT. The X-Vault-Token header is optional; if
    given, the session is revoked only if it belongs to the current user
    (another user's token is silently ignored). Always returns 204.

    Note: JWTs are stateless and remain valid until they expire, but without
    a vault session they cannot be used to read or write vault entries.
    """
    if x_vault_token:
        vault_session_store.revoke(x_vault_token, current_user.id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get current authenticated user",
)
def get_me(current_user: User = Depends(get_current_user)) -> UserResponse:
    """Return the currently authenticated user's profile.

    Requires a valid Bearer JWT token in the Authorization header.
    Never includes password_hash in the response.
    """
    return UserResponse.model_validate(current_user)
