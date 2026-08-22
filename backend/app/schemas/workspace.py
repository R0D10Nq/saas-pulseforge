import uuid
from datetime import datetime
from pydantic import EmailStr, Field
from app.models.workspace import WorkspaceRole
from app.schemas.common import APIModel
from app.schemas.user import UserOut


class WorkspaceBase(APIModel):
    name: str = Field(..., min_length=2, max_length=255)
    slug: str | None = Field(default=None, min_length=2, max_length=255)


class WorkspaceCreate(WorkspaceBase):
    pass


class WorkspaceUpdate(APIModel):
    name: str | None = Field(default=None, min_length=2, max_length=255)
    retention_days: int | None = Field(default=None, ge=1, le=365)


class WorkspaceOut(APIModel):
    id: uuid.UUID
    name: str
    slug: str
    retention_days: int
    created_at: datetime
    updated_at: datetime
    role: WorkspaceRole | None = None
    members_count: int | None = None
    projects_count: int | None = None


class MemberCreate(APIModel):
    email: EmailStr
    role: WorkspaceRole = WorkspaceRole.MEMBER


class MemberUpdate(APIModel):
    role: WorkspaceRole


class WorkspaceMemberOut(APIModel):
    id: uuid.UUID
    workspace_id: uuid.UUID
    user_id: uuid.UUID
    role: WorkspaceRole
    created_at: datetime
    user: UserOut
