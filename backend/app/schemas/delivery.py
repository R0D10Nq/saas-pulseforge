import uuid
from datetime import datetime
from typing import Any, Dict, Optional
from app.models.delivery import DeliveryStatus
from app.schemas.common import APIModel


class DeliveryOut(APIModel):
    id: uuid.UUID
    event_id: uuid.UUID
    attempt_number: int
    status: DeliveryStatus
    started_at: datetime
    finished_at: datetime | None = None
    duration_ms: int | None = None
    response_status: int | None = None
    response_headers: Optional[Dict[str, Any]] = None
    response_body: str | None = None
    error_message: str | None = None
    is_manual_replay: bool
