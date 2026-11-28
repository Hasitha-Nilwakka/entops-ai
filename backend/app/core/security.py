from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError
from fastapi import HTTPException, status

from app.core.config import get_settings

__hasher = PasswordHasher(
    time_cost=3,
    memory_cost=65_536,
    parallelism=4,
    hash_len=32,
    salt_len=16,
)


@dataclass(frozen=True, slots=True)
class TokenPayload:
    """Validated, typed claims extracted from a verified JWT access token."""

    sub: str
    email: str
    iat: int
    exp: int


def hash_password(password: str) -> str:
    """Hash a password."""
    return __hasher.hash(password)


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a password. Returns True if the password is correct, False otherwise."""
    try:
        __hasher.verify(stored_hash, password)
        return True
    except (VerifyMismatchError, InvalidHashError):
        return False


def create_access_token(
    user_id: str, email: str, *, expires_delta: timedelta | None = None
) -> str:
    """Create a new JWT access token for the given user.

    Args:
        user_id: The ID of the user.
        email: The email of the user.
        expires_delta: The expiration time delta.

    Returns:
        The JWT access token.
    """
    settings = get_settings()
    now = datetime.now(UTC)
    expire = now + (expires_delta or timedelta(minutes=settings.jwt_expire_minutes))
    claims = {
        "sub": str(user_id),
        "email": email,
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
    }
    return jwt.encode(claims, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> TokenPayload:
    """
    Decode and validate an access token.

    Args:
        token: The JWT access token to decode.

    Returns:
        The validated token payload.

    Raises:
        HTTPException: If the token is invalid or expired.
    """
    settings = get_settings()
    auth_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired authentication token",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        raw = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
            options={"require": ["sub", "exp", "iat", "email"]},
        )
    except jwt.PyJWTError as err:
        raise auth_error from err

    sub = raw.get("sub")
    if not isinstance(sub, str) or not sub:
        raise auth_error
    email = raw.get("email")
    if not isinstance(email, str) or not email:
        raise auth_error

    return TokenPayload(
        sub=sub,
        email=email,
        iat=int(raw["iat"]),
        exp=int(raw["exp"]),
    )
