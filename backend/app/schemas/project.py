import uuid
from datetime import datetime
from pydantic import Field
from app.schemas.common import APIModel


class ProjectBase(APIModel):
    name: str = Field(..., min_length=2, max_length=255)
    slug: str | None = Field(default=None, max_length=255)
    description: str | None = Field(default=None, max_length=1000)
    is_active: bool = True
    retention_days: int = Field(default=30, ge=1, le=365)


class ProjectCreate(ProjectBase):
    pass


class ProjectUpdate(APIModel):
    name: str | None = Field(default=None, min_length=2, max_length=255)
    description: str | None = Field(default=None, max_length=1000)
    is_active: bool | None = None
    retention_days: int | None = Field(default=None, ge=1, le=365)


class ProjectOut(APIModel):
    id: uuid.UUID
    workspace_id: uuid.UUID
    name: str
    slug: str
    description: str | None = None
    is_active: bool
    retention_days: int
    created_at: datetime
    updated_at: datetime
    endpoints_count: int | None = None
