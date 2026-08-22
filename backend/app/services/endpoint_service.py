import uuid
from datetime import datetime, timedelta, timezone
from typing import List, Optional
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import ErrorCode, PulseForgeException
from app.core.security import generate_endpoint_credentials
from app.core.ssrf import validate_target_url
from app.models.audit_log import AuditAction
from app.models.delivery import Delivery, DeliveryStatus
from app.models.endpoint import Endpoint
from app.models.event import Event
from app.schemas.endpoint import EndpointCreate, EndpointOut, EndpointUpdate
from app.services.audit_service import AuditService


class EndpointService:
    @staticmethod
    def calculate_health_status(total_24h: int, success_rate: float) -> str:
        """
        Healthy: success rate >= 99%
        Degraded: 95% <= success rate < 99%
        Down: success rate < 95%
        """
        if total_24h == 0:
            return "Healthy"
        if success_rate >= 99.0:
            return "Healthy"
        elif success_rate >= 95.0:
            return "Degraded"
        else:
            return "Down"

    @staticmethod
    async def list_endpoints(
        db: AsyncSession,
        project_id: uuid.UUID,
    ) -> List[EndpointOut]:
        """Список эндпоинтов проекта со статистикой и статусом здоровья."""
        stmt = (
            select(Endpoint)
            .where(
                Endpoint.project_id == project_id,
                Endpoint.is_deleted.is_(False),
            )
            .order_by(Endpoint.created_at.asc())
        )
        result = await db.execute(stmt)
        endpoints = list(result.scalars().all())

        now = datetime.now(timezone.utc)
        since_24h = now - timedelta(hours=24)

        output = []
        for ep in endpoints:
            # Общее количество событий
            ev_count_stmt = select(func.count(Event.id)).where(Event.endpoint_id == ep.id)
            total_events = (await db.execute(ev_count_stmt)).scalar() or 0

            # События за 24ч для расчета здоровья
            ev_24h_stmt = select(func.count(Event.id)).where(
                Event.endpoint_id == ep.id,
                Event.received_at >= since_24h,
            )
            total_24h = (await db.execute(ev_24h_stmt)).scalar() or 0

            # Успешные доставки за 24ч
            succ_24h_stmt = (
                select(func.count(Delivery.id))
                .join(Event, Event.id == Delivery.event_id)
                .where(
                    Event.endpoint_id == ep.id,
                    Delivery.status == DeliveryStatus.SUCCESS,
                    Delivery.started_at >= since_24h,
                )
            )
            succ_24h = (await db.execute(succ_24h_stmt)).scalar() or 0

            success_rate = (succ_24h / total_24h * 100.0) if total_24h > 0 else 100.0
            health_status = EndpointService.calculate_health_status(total_24h, success_rate)

            output.append(
                EndpointOut(
                    id=ep.id,
                    project_id=ep.project_id,
                    name=ep.name,
                    public_key=ep.public_key,
                    target_url=ep.target_url,
                    is_active=ep.is_active,
                    timeout_seconds=ep.timeout_seconds,
                    max_retries=ep.max_retries,
                    retry_backoff_seconds=ep.retry_backoff_seconds,
                    created_at=ep.created_at,
                    updated_at=ep.updated_at,
                    last_event_at=ep.last_event_at,
                    events_count=total_events,
                    success_rate=round(success_rate, 1),
                    health_status=health_status,
                )
            )
        return output

    @staticmethod
    async def create_endpoint(
        db: AsyncSession,
        workspace_id: uuid.UUID,
        project_id: uuid.UUID,
        user_id: uuid.UUID,
        data: EndpointCreate,
        ip_address: str | None = None,
    ) -> Endpoint:
        """Создание нового вебхук-эндпоинта с генерацией ключей и защитой SSRF."""
        # SSRF валидация целевого URL
        validate_target_url(data.target_url)

        public_key, secret = generate_endpoint_credentials()

        endpoint = Endpoint(
            project_id=project_id,
            name=data.name,
            public_key=public_key,
            target_url=data.target_url,
            secret=secret,
            is_active=data.is_active,
            timeout_seconds=data.timeout_seconds,
            max_retries=data.max_retries,
            retry_backoff_seconds=data.retry_backoff_seconds,
        )
        db.add(endpoint)
        await db.flush()

        await AuditService.log_action(
            db=db,
            workspace_id=workspace_id,
            user_id=user_id,
            action=AuditAction.ENDPOINT_CREATED,
            entity_type="Endpoint",
            entity_id=str(endpoint.id),
            metadata={"name": endpoint.name, "public_key": endpoint.public_key, "target_url": endpoint.target_url},
            ip_address=ip_address,
        )
        return endpoint

    @staticmethod
    async def update_endpoint(
        db: AsyncSession,
        workspace_id: uuid.UUID,
        endpoint: Endpoint,
        user_id: uuid.UUID,
        data: EndpointUpdate,
        ip_address: str | None = None,
    ) -> Endpoint:
        """Обновление эндпоинта."""
        if data.target_url is not None:
            validate_target_url(data.target_url)
            endpoint.target_url = data.target_url
        if data.name is not None:
            endpoint.name = data.name
        if data.timeout_seconds is not None:
            endpoint.timeout_seconds = data.timeout_seconds
        if data.max_retries is not None:
            endpoint.max_retries = data.max_retries
        if data.retry_backoff_seconds is not None:
            endpoint.retry_backoff_seconds = data.retry_backoff_seconds
        if data.is_active is not None:
            old_active = endpoint.is_active
            endpoint.is_active = data.is_active
            if old_active != data.is_active:
                action = AuditAction.ENDPOINT_ENABLED if data.is_active else AuditAction.ENDPOINT_DISABLED
                await AuditService.log_action(
                    db=db,
                    workspace_id=workspace_id,
                    user_id=user_id,
                    action=action,
                    entity_type="Endpoint",
                    entity_id=str(endpoint.id),
                    metadata={"name": endpoint.name},
                    ip_address=ip_address,
                )

        await db.flush()

        await AuditService.log_action(
            db=db,
            workspace_id=workspace_id,
            user_id=user_id,
            action=AuditAction.ENDPOINT_UPDATED,
            entity_type="Endpoint",
            entity_id=str(endpoint.id),
            metadata={"name": endpoint.name, "target_url": endpoint.target_url},
            ip_address=ip_address,
        )
        return endpoint

    @staticmethod
    async def delete_endpoint(
        db: AsyncSession,
        workspace_id: uuid.UUID,
        endpoint: Endpoint,
        user_id: uuid.UUID,
        ip_address: str | None = None,
    ) -> None:
        """Мягкое удаление эндпоинта."""
        endpoint.is_deleted = True
        await db.flush()

        await AuditService.log_action(
            db=db,
            workspace_id=workspace_id,
            user_id=user_id,
            action=AuditAction.ENDPOINT_DELETED,
            entity_type="Endpoint",
            entity_id=str(endpoint.id),
            metadata={"name": endpoint.name, "public_key": endpoint.public_key},
            ip_address=ip_address,
        )
