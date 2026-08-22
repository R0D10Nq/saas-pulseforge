import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional
from app.models.event import EventStatus
from app.schemas.common import APIModel
from app.schemas.delivery import DeliveryOut


class IngestResponse(APIModel):
    event_id: uuid.UUID
    status: str = "accepted"
    message: str = "Событие успешно принято в обработку"


class EventOut(APIModel):
    id: uuid.UUID
    endpoint_id: uuid.UUID
    external_event_id: str | None = None
    event_type: str
    request_method: str
    content_type: str | None = None
    source_ip: str | None = None
    received_at: datetime
    status: EventStatus
    deliveries_count: int | None = None
    last_delivery_status: str | None = None
    last_duration_ms: int | None = None
    endpoint_name: str | None = None
    project_id: uuid.UUID | None = None
    project_name: str | None = None


class EventDetailOut(EventOut):
    headers: Dict[str, Any]
    payload: Optional[Any] = None
    raw_body: str | None = None
    deliveries: List[DeliveryOut] = []


class EventFilterParams(APIModel):
    status: Optional[EventStatus] = None
    endpoint_id: Optional[uuid.UUID] = None
    project_id: Optional[uuid.UUID] = None
    event_type: Optional[str] = None
    date_from: Optional[datetime] = None
    date_to: Optional[datetime] = None
    search: Optional[str] = None
