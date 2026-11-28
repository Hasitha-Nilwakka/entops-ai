from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints

TrimmedEmail = Annotated[EmailStr, StringConstraints(strip_whitespace=True)]


class LoginRequest(BaseModel):
    """
    Schema for login request.
    """

    model_config = ConfigDict(extra="forbid")
    email: TrimmedEmail
    password: str = Field(min_length=8, max_length=128)


class UserOut(BaseModel):
    """
    Schema for user response.
    """

    model_config = ConfigDict(from_attributes=True, extra="forbid")
    id: UUID
    email: TrimmedEmail
    full_name: str
    department: str
    roles: list[str]


class TokenResponse(BaseModel):
    """
    Schema for token response.
    """

    model_config = ConfigDict(extra="forbid")
    access_token: str
    token_type: str = "bearer"
    user: UserOut
