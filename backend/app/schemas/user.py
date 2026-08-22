import uuid
from datetime import datetime
from pydantic import EmailStr, Field
from app.schemas.common import APIModel


class UserOut(APIModel):
    id: uuid.UUID
    email: EmailStr
    first_name: str
    last_name: str
    is_active: bool
    created_at: datetime
    last_login_at: datetime | None = None


class UserUpdate(APIModel):
    first_name: str | None = Field(default=None, max_length=100)
    last_name: str | None = Field(default=None, max_length=100)
    password: str | None = Field(default=None, min_length=8, max_length=128)
