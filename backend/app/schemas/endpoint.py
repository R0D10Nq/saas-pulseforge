import uuid
from datetime import datetime
from pydantic import Field, HttpUrl
from app.schemas.common import APIModel


class EndpointBase(APIModel):
    name: str = Field(..., min_length=2, max_length=255)
    target_url: str = Field(..., max_length=2048)
    is_active: bool = True
    timeout_seconds: int = Field(default=10, ge=1, le=60)
    max_retries: int = Field(default=3, ge=0, le=10)
    retry_backoff_seconds: int = Field(default=5, ge=1, le=300)


class EndpointCreate(EndpointBase):
    pass


class EndpointUpdate(APIModel):
    name: str | None = Field(default=None, min_length=2, max_length=255)
    target_url: str | None = Field(default=None, max_length=2048)
    is_active: bool | None = None
    timeout_seconds: int | None = Field(default=None, ge=1, le=60)
    max_retries: int | None = Field(default=None, ge=0, le=10)
    retry_backoff_seconds: int | None = Field(default=None, ge=1, le=300)


class EndpointOut(APIModel):
    id: uuid.UUID
    project_id: uuid.UUID
    name: str
    public_key: str
    target_url: str
    is_active: bool
    timeout_seconds: int
    max_retries: int
    retry_backoff_seconds: int
    created_at: datetime
    updated_at: datetime
    last_event_at: datetime | None = None
    events_count: int | None = None
    success_rate: float | None = None
    health_status: str | None = None


class EndpointCreatedOut(EndpointOut):
    secret: str
