import enum
import uuid
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Any, Dict, List, Optional
from sqlalchemy import DateTime, Enum as SQLEnum, ForeignKey, JSON, String, Text, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.endpoint import Endpoint
    from app.models.delivery import Delivery


class EventStatus(str, enum.Enum):
    RECEIVED = "RECEIVED"
    PROCESSING = "PROCESSING"
    DELIVERED = "DELIVERED"
    FAILED = "FAILED"
    PARTIAL_FAILURE = "PARTIAL_FAILURE"


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Event(Base):
    __tablename__ = "events"
    __table_args__ = (
        Index("ix_events_endpoint_received", "endpoint_id", "received_at"),
        Index("ix_events_endpoint_external_id", "endpoint_id", "external_event_id"),
        Index("ix_events_status_received", "status", "received_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    endpoint_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("endpoints.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    external_event_id: Mapped[str | None] = mapped_column(
        String(255),
        index=True,
        nullable=True,
    )
    event_type: Mapped[str] = mapped_column(
        String(100),
        default="webhook",
        nullable=False,
    )
    request_method: Mapped[str] = mapped_column(
        String(10),
        default="POST",
        nullable=False,
    )
    content_type: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )
    headers: Mapped[Dict[str, Any]] = mapped_column(
        JSON,
        default=dict,
        nullable=False,
    )
    payload: Mapped[Optional[Any]] = mapped_column(
        JSON,
        nullable=True,
    )
    raw_body: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    source_ip: Mapped[str | None] = mapped_column(
        String(64),
        nullable=True,
    )
    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        index=True,
        nullable=False,
    )
    status: Mapped[EventStatus] = mapped_column(
        SQLEnum(EventStatus, name="eventstatus", native_enum=False),
        default=EventStatus.RECEIVED,
        index=True,
        nullable=False,
    )

    # Relationships
    endpoint: Mapped["Endpoint"] = relationship(
        "Endpoint",
        back_populates="events",
    )
    deliveries: Mapped[List["Delivery"]] = relationship(
        "Delivery",
        back_populates="event",
        cascade="all, delete-orphan",
        order_by="Delivery.attempt_number",
    )
