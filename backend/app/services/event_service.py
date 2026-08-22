import json
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple
from sqlalchemy import desc, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import settings
from app.core.errors import ErrorCode, PulseForgeException
from app.core.security import verify_hmac_sha256
from app.models.audit_log import AuditAction
from app.models.delivery import Delivery, DeliveryStatus
from app.models.endpoint import Endpoint
from app.models.event import Event, EventStatus
from app.models.project import Project
from app.models.workspace import Workspace
from app.schemas.event import EventDetailOut, EventFilterParams, EventOut
from app.services.audit_service import AuditService


class EventService:
    @staticmethod
    async def ingest_event(
        db: AsyncSession,
        public_key: str,
        raw_body: bytes,
        headers: Dict[str, str],
        method: str = "POST",
        content_type: Optional[str] = None,
        source_ip: Optional[str] = None,
    ) -> Event:
        """
        Прием входящего вебхук-события:
        1. Поиск активного эндпоинта.
        2. Проверка подписи HMAC (если предоставлена).
        3. Проверка идемпотентности по X-Event-ID.
        4. Парсинг payload (JSON или сохранение как сырой текст).
        5. Сохранение Event в БД.
        6. Запуск фоновой задачи доставки Celery.
        """
        # Поиск эндпоинта
        stmt = (
            select(Endpoint)
            .options(selectinload(Endpoint.project))
            .where(
                Endpoint.public_key == public_key,
                Endpoint.is_deleted.is_(False),
            )
        )
        result = await db.execute(stmt)
        endpoint = result.scalar_one_or_none()

        if not endpoint:
            raise PulseForgeException(
                code=ErrorCode.ENDPOINT_NOT_FOUND,
                message="Эндпоинт с указанным публичным ключом не найден",
                status_code=404,
            )

        if not endpoint.is_active:
            raise PulseForgeException(
                code=ErrorCode.ENDPOINT_DISABLED,
                message="Эндпоинт отключен и не принимает входящие события",
                status_code=400,
            )

        # Проверка HMAC подписи, если заголовок передан
        sig_header = (
            headers.get("x-pulseforge-signature")
            or headers.get("x-hub-signature-256")
            or headers.get("x-signature-sha256")
            or headers.get("x-signature")
        )
        if sig_header:
            clean_sig = sig_header.replace("sha256=", "").strip()
            if not verify_hmac_sha256(endpoint.secret, raw_body, clean_sig):
                raise PulseForgeException(
                    code=ErrorCode.INVALID_SIGNATURE,
                    message="Неверная цифровая подпись HMAC SHA-256",
                    status_code=401,
                )

        # Проверка заголовка идемпотентности
        external_event_id = (
            headers.get("x-event-id")
            or headers.get("idempotency-key")
            or headers.get("x-idempotency-key")
        )

        if external_event_id:
            existing_stmt = select(Event).where(
                Event.endpoint_id == endpoint.id,
                Event.external_event_id == external_event_id,
            )
            existing_event = (await db.execute(existing_stmt)).scalar_one_or_none()
            if existing_event:
                # Идемпотентный возврат уже принятого события
                return existing_event

        # Безопасный парсинг payload
        payload_json = None
        raw_text = None
        event_type = "webhook"

        if raw_body:
            try:
                raw_text = raw_body.decode("utf-8", errors="replace")
                payload_json = json.loads(raw_text)
                if isinstance(payload_json, dict):
                    event_type = (
                        payload_json.get("type")
                        or payload_json.get("event")
                        or payload_json.get("action")
                        or "webhook"
                    )
            except Exception:
                # Если это не JSON, сохраняем как текст
                payload_json = None

        now = datetime.now(timezone.utc)
        endpoint.last_event_at = now

        event = Event(
            endpoint_id=endpoint.id,
            external_event_id=external_event_id,
            event_type=str(event_type)[:100],
            request_method=method,
            content_type=content_type,
            headers=headers,
            payload=payload_json,
            raw_body=raw_text,
            source_ip=source_ip,
            received_at=now,
            status=EventStatus.RECEIVED,
        )
        db.add(event)
        await db.flush()

        # Запуск фоновой задачи Celery
        try:
            from app.workers.tasks import deliver_event_task
            deliver_event_task.delay(str(event.id))
        except Exception:
            # Если Celery/Redis временно недоступен, событие уже сохранено со статусом RECEIVED
            pass

        return event

    @staticmethod
    async def list_workspace_events(
        db: AsyncSession,
        workspace_id: uuid.UUID,
        params: EventFilterParams,
        page: int = 1,
        page_size: int = 25,
    ) -> Tuple[List[EventOut], int]:
        """Получение списка событий рабочего пространства с серверной пагинацией и фильтрами."""
        # Базовый запрос с изоляцией по workspace_id
        base_query = (
            select(Event, Endpoint.name.label("endpoint_name"), Project.id.label("project_id"), Project.name.label("project_name"))
            .join(Endpoint, Endpoint.id == Event.endpoint_id)
            .join(Project, Project.id == Endpoint.project_id)
            .where(
                Project.workspace_id == workspace_id,
                Project.is_deleted.is_(False),
                Endpoint.is_deleted.is_(False),
            )
        )

        # Применение фильтров
        if params.status:
            base_query = base_query.where(Event.status == params.status)
        if params.endpoint_id:
            base_query = base_query.where(Event.endpoint_id == params.endpoint_id)
        if params.project_id:
            base_query = base_query.where(Project.id == params.project_id)
        if params.event_type:
            base_query = base_query.where(Event.event_type.ilike(f"%{params.event_type}%"))
        if params.date_from:
            base_query = base_query.where(Event.received_at >= params.date_from)
        if params.date_to:
            base_query = base_query.where(Event.received_at <= params.date_to)
        if params.search:
            search_pattern = f"%{params.search}%"
            base_query = base_query.where(
                or_(
                    Event.event_type.ilike(search_pattern),
                    Event.external_event_id.ilike(search_pattern),
                    Endpoint.name.ilike(search_pattern),
                )
            )

        # Подсчет общего количества
        count_stmt = select(func.count()).select_from(base_query.subquery())
        total = (await db.execute(count_stmt)).scalar() or 0

        # Получение страницы
        offset = (page - 1) * page_size
        paged_stmt = base_query.order_by(Event.received_at.desc()).limit(page_size).offset(offset)
        result = await db.execute(paged_stmt)
        rows = result.all()

        event_items = []
        for event, ep_name, prj_id, prj_name in rows:
            # Получаем последнюю доставку
            deliv_stmt = (
                select(Delivery)
                .where(Delivery.event_id == event.id)
                .order_by(Delivery.attempt_number.desc())
                .limit(1)
            )
            last_delivery = (await db.execute(deliv_stmt)).scalar_one_or_none()

            # Общее количество попыток доставок
            deliv_count_stmt = select(func.count(Delivery.id)).where(Delivery.event_id == event.id)
            deliv_count = (await db.execute(deliv_count_stmt)).scalar() or 0

            event_items.append(
                EventOut(
                    id=event.id,
                    endpoint_id=event.endpoint_id,
                    external_event_id=event.external_event_id,
                    event_type=event.event_type,
                    request_method=event.request_method,
                    content_type=event.content_type,
                    source_ip=event.source_ip,
                    received_at=event.received_at,
                    status=event.status,
                    deliveries_count=deliv_count,
                    last_delivery_status=last_delivery.status.value if last_delivery else None,
                    last_duration_ms=last_delivery.duration_ms if last_delivery else None,
                    endpoint_name=ep_name,
                    project_id=prj_id,
                    project_name=prj_name,
                )
            )

        return event_items, total

    @staticmethod
    async def get_event_detail(
        db: AsyncSession,
        workspace_id: uuid.UUID,
        event_id: uuid.UUID,
    ) -> EventDetailOut:
        """Получение подробной информации о событии с историей доставок и проверкой tenant isolation."""
        stmt = (
            select(Event, Endpoint.name.label("endpoint_name"), Project.id.label("project_id"), Project.name.label("project_name"))
            .join(Endpoint, Endpoint.id == Event.endpoint_id)
            .join(Project, Project.id == Endpoint.project_id)
            .options(selectinload(Event.deliveries))
            .where(
                Event.id == event_id,
                Project.workspace_id == workspace_id,
            )
        )
        result = await db.execute(stmt)
        row = result.first()

        if not row:
            raise PulseForgeException(
                code=ErrorCode.EVENT_NOT_FOUND,
                message="Событие не найдено в данном рабочем пространстве",
                status_code=404,
            )

        event, ep_name, prj_id, prj_name = row
        last_delivery = event.deliveries[-1] if event.deliveries else None

        return EventDetailOut(
            id=event.id,
            endpoint_id=event.endpoint_id,
            external_event_id=event.external_event_id,
            event_type=event.event_type,
            request_method=event.request_method,
            content_type=event.content_type,
            source_ip=event.source_ip,
            received_at=event.received_at,
            status=event.status,
            deliveries_count=len(event.deliveries),
            last_delivery_status=last_delivery.status.value if last_delivery else None,
            last_duration_ms=last_delivery.duration_ms if last_delivery else None,
            endpoint_name=ep_name,
            project_id=prj_id,
            project_name=prj_name,
            headers=event.headers,
            payload=event.payload,
            raw_body=event.raw_body,
            deliveries=event.deliveries,
        )

    @staticmethod
    async def replay_event(
        db: AsyncSession,
        workspace_id: uuid.UUID,
        user_id: uuid.UUID,
        event_id: uuid.UUID,
        ip_address: str | None = None,
    ) -> Delivery:
        """
        Ручной повторный запуск доставки события (Replay).
        Создает новую запись Delivery, обновляет статус и ставит задачу в очередь.
        """
        stmt = (
            select(Event)
            .join(Endpoint, Endpoint.id == Event.endpoint_id)
            .join(Project, Project.id == Endpoint.project_id)
            .options(selectinload(Event.endpoint), selectinload(Event.deliveries))
            .where(
                Event.id == event_id,
                Project.workspace_id == workspace_id,
                Project.is_deleted.is_(False),
            )
        )
        result = await db.execute(stmt)
        event = result.scalar_one_or_none()

        if not event:
            raise PulseForgeException(
                code=ErrorCode.EVENT_NOT_FOUND,
                message="Событие не найдено",
                status_code=404,
            )

        if not event.endpoint or event.endpoint.is_deleted or not event.endpoint.is_active:
            raise PulseForgeException(
                code=ErrorCode.REPLAY_NOT_ALLOWED,
                message="Повторная отправка невозможна: эндпоинт отключен или удален",
                status_code=400,
            )

        next_attempt = (len(event.deliveries) + 1) if event.deliveries else 1

        new_delivery = Delivery(
            event_id=event.id,
            attempt_number=next_attempt,
            status=DeliveryStatus.PENDING,
            is_manual_replay=True,
        )
        db.add(new_delivery)
        event.status = EventStatus.PROCESSING
        await db.flush()

        await AuditService.log_action(
            db=db,
            workspace_id=workspace_id,
            user_id=user_id,
            action=AuditAction.EVENT_REPLAYED,
            entity_type="Event",
            entity_id=str(event.id),
            metadata={"attempt_number": next_attempt, "delivery_id": str(new_delivery.id)},
            ip_address=ip_address,
        )

        # Ставим задачу в Celery
        try:
            from app.workers.tasks import deliver_event_task
            deliver_event_task.delay(str(event.id), str(new_delivery.id))
        except Exception:
            pass

        return new_delivery
