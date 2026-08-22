import uuid
from datetime import datetime
from pydantic import EmailStr, Field
from app.schemas.common import APIModel


class RegisterRequest(APIModel):
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    first_name: str = Field(default="", max_length=100)
    last_name: str = Field(default="", max_length=100)
    workspace_name: str = Field(default="Мое пространство", min_length=2, max_length=100)


class LoginRequest(APIModel):
    email: EmailStr
    password: str


class RefreshTokenRequest(APIModel):
    refresh_token: str


class TokenResponse(APIModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class UserProfile(APIModel):
    id: uuid.UUID
    email: EmailStr
    first_name: str
    last_name: str
    is_active: bool
    created_at: datetime
    last_login_at: datetime | None = None
