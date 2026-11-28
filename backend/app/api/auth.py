from fastapi import APIRouter, HTTPException, status

from app.api.deps import CurrentUserDep, DBSessionDep
from app.core.security import create_access_token, verify_password
from app.models.governance import AuditLogs
from app.models.user import Users
from app.schemas.auth import LoginRequest, TokenResponse, UserOut

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: DBSessionDep) -> TokenResponse:
    user = db.query(Users).filter(Users.email == payload.email).first()
    if (
        not user
        or not user.is_active
        or not verify_password(payload.password, user.password_hash)
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
        )

    db.add(
        AuditLogs(
            user_id=user.id,
            event_type="auth_login",
            details_json={"email": user.email},
        )
    )
    db.commit()

    return TokenResponse(
        access_token=create_access_token(str(user.id), user.email),
        user=UserOut.model_validate(user),
    )


@router.get("/me", response_model=UserOut)
def get_current_me(current_user: CurrentUserDep) -> UserOut:
    return UserOut.model_validate(current_user)


@router.get("/personas", response_model=list[UserOut])
def list_personas(db: DBSessionDep) -> list[UserOut]:
    """Return active demo personas (without password hashes) for UI switching."""
    users = (
        db.query(Users).filter(Users.is_active.is_(True)).order_by(Users.email).all()
    )
    return [UserOut.model_validate(u) for u in users]
