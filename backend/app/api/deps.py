import logging
from collections.abc import Callable
from typing import Annotated
from uuid import UUID

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.security import decode_access_token
from app.db.session import get_db
from app.models.governance import AuditLogs
from app.models.user import Users

logger = logging.getLogger(__name__)

# Dependency for JWT bearer token authentication.
_bearer_schema = HTTPBearer(auto_error=True)

# Dependency to get the settings
SettingsDep = Annotated[Settings, Depends(get_settings)]

# Dependency to get the database session
DBSessionDep = Annotated[Session, Depends(get_db)]

# Forbidden client-supplied role override headers
FORBIDDEN_ROLE_HEADERS: frozenset[str] = frozenset(
    {"x-user-role", "x-override-roles", "x-roles"}
)


def get_current_user(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(_bearer_schema)],
    db: DBSessionDep,
) -> Users:
    # Reject any client-supplied role override headers
    spoofed = [h for h in request.headers if h.lower() in FORBIDDEN_ROLE_HEADERS]
    if spoofed:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Forbidden role headers detected",
        )

    payload = decode_access_token(credentials.credentials)
    try:
        user_id = UUID(payload.sub)
    except ValueError as err:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        ) from err

    user = db.query(Users).filter(Users.id == user_id).first()
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials or user is not active",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


# Dependency to get the current user
CurrentUserDep = Annotated[Users, Depends(get_current_user)]


def require_roles(*required: str) -> Callable[..., Users]:
    """Enforce that the authenticated user holds at least one required role."""

    required_set = set(required)

    def _role_guard(
        request: Request,
        current_user: CurrentUserDep,
        db: DBSessionDep,
    ) -> Users:
        user_roles = set(current_user.roles or [])
        if not (required_set & user_roles):
            db.add(
                AuditLogs(
                    user_id=current_user.id,
                    event_type="access_denied",
                    resource_type="endpoint",
                    resource_id=str(request.url.path),
                    details_json={
                        "required_roles": sorted(required_set),
                        "user_roles": sorted(user_roles),
                        "method": request.method,
                    },
                )
            )
            db.commit()
            logger.warning(
                "Access denied for user %s on %s (required=%s, actual=%s)",
                current_user.email,
                request.url.path,
                sorted(required_set),
                sorted(user_roles),
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient role permissions",
            )
        return current_user

    return _role_guard
