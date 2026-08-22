import json
import time
import uuid
from datetime import datetime, timezone
from typing import Optional
import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import settings
from app.core.logging import get_logger
from app.core.security import compute_hmac_sha256
from app.core.ssrf import validate_target_url
from app.models.delivery import Delivery, DeliveryStatus
from app.models.endpoint import Endpoint
from app.models.event import Event, EventStatus

logger = get_logger("delivery_service")

RETRYABLE_STATUS_CODES = {408, 429, 500, 502, 503, 504}
NON_RETRYABLE_STATUS_CODES = {400, 401, 403, 404, 405, 410, 413, 415, 422}


def is_status_retryable(status_code: Optional[int], exc: Optional[Exception]) -> bool:
    """Определение, подлежит ли ошибка повторной попытке (Retryable)."""
    if exc is not None:
        if isinstance(
            exc,
            (
                httpx.TimeoutException,
                httpx.ConnectError,
                httpx.ConnectTimeout,
                httpx.ReadTimeout,
                httpx.WriteTimeout,
                httpx.NetworkError,
                httpx.RemoteProtocolError,
            ),
        ):
            return True
        return False

    if status_code is not None:
        if status_code in RETRYABLE_STATUS_CODES:
            return True
        if status_code in NON_RETRYABLE_STATUS_CODES:
            return False
        if status_code >= 500:
            return True

    return False


class DeliveryService:
    @staticmethod
    async def execute_delivery(
        db: AsyncSession,
        event_id: uuid.UUID,
        delivery_id: Optional[uuid.UUID] = None,
    ) -> tuple[Delivery, bool]:
        """
        Выполнение попытки доставки вебхука к целевому URL:
        1. Загрузка Event и Endpoint.
        2. Подготовка и отправка HTTP-запроса с HMAC подписью и таймаутом.
        3. Запись результатов в Delivery.
        4. Обновление статуса Event и принятие решения о необходимости повтора.
        Возвращает (delivery, should_schedule_retry).
        """
        stmt = (
            select(Event)
            .options(selectinload(Event.endpoint).selectinload(Endpoint.project))
            .where(Event.id == event_id)
        )
        result = await db.execute(stmt)
        event = result.scalar_one_or_none()

        if not event:
            logger.error("Event not found for delivery", event_id=str(event_id))
            return None, False  # type: ignore

        endpoint = event.endpoint
        if not endpoint or endpoint.is_deleted:
            logger.warn("Endpoint deleted, aborting delivery", event_id=str(event_id))
            event.status = EventStatus.FAILED
            await db.flush()
            return None, False  # type: ignore

        # Поиск или создание записи Delivery
        delivery = None
        if delivery_id:
            deliv_stmt = select(Delivery).where(Delivery.id == delivery_id)
            delivery = (await db.execute(deliv_stmt)).scalar_one_or_none()

        if not delivery:
            # Считаем количество существующих попыток
            count_stmt = (
                select(Delivery)
                .where(Delivery.event_id == event.id)
                .order_by(Delivery.attempt_number.desc())
            )
            existing_deliveries = list((await db.execute(count_stmt)).scalars().all())
            attempt_number = (existing_deliveries[0].attempt_number + 1) if existing_deliveries else 1

            delivery = Delivery(
                event_id=event.id,
                attempt_number=attempt_number,
                status=DeliveryStatus.PENDING,
                started_at=datetime.now(timezone.utc),
            )
            db.add(delivery)
            await db.flush()

        event.status = EventStatus.PROCESSING

        # Подготовка тела запроса
        raw_body_bytes = b""
        if event.payload is not None:
            raw_body_bytes = json.dumps(event.payload, ensure_ascii=False).encode("utf-8")
        elif event.raw_body:
            raw_body_bytes = event.raw_body.encode("utf-8")

        # Вычисление HMAC подписи
        signature = compute_hmac_sha256(endpoint.secret, raw_body_bytes)

        # Подготовка заголовков
        outbound_headers = {
            "Content-Type": event.content_type or "application/json",
            "User-Agent": "PulseForge-Webhook-Delivery/1.0",
            "X-PulseForge-Event-ID": str(event.id),
            "X-PulseForge-Delivery-ID": str(delivery.id),
            "X-PulseForge-Attempt": str(delivery.attempt_number),
            "X-PulseForge-Signature": signature,
        }
        if event.external_event_id:
            outbound_headers["X-Event-ID"] = event.external_event_id

        start_time = time.time()
        response_status = None
        response_headers = None
        response_body = None
        error_message = None
        is_success = False
        caught_exception = None

        # Валидация SSRF перед отправкой
        try:
            target_url = validate_target_url(endpoint.target_url)
        except Exception as ssrf_err:
            delivery.status = DeliveryStatus.FAILED
            delivery.finished_at = datetime.now(timezone.utc)
            delivery.duration_ms = 0
            delivery.error_message = f"SSRF Blocked: {str(ssrf_err)}"
            event.status = EventStatus.FAILED
            await db.flush()
            logger.error("SSRF validation failed for delivery", error=str(ssrf_err), url=endpoint.target_url)
            return delivery, False

        # Выполнение HTTP запроса
        timeout_val = float(endpoint.timeout_seconds or settings.DEFAULT_DELIVERY_TIMEOUT_SECONDS)
        try:
            async with httpx.AsyncClient(timeout=timeout_val, follow_redirects=True) as client:
                resp = await client.request(
                    method=event.request_method or "POST",
                    url=target_url,
                    headers=outbound_headers,
                    content=raw_body_bytes,
                )
                duration_ms = int((time.time() - start_time) * 1000)
                response_status = resp.status_code
                response_headers = dict(resp.headers)
                response_body = resp.text[:5000]  # Безопасное усечение до 5 КБ

                if 200 <= resp.status_code < 300:
                    is_success = True
                else:
                    error_message = f"Целевой эндпоинт вернул HTTP {resp.status_code}"
        except httpx.TimeoutException as ex:
            duration_ms = int((time.time() - start_time) * 1000)
            caught_exception = ex
            error_message = f"Превышен таймаут ответа ({timeout_val}с)"
        except Exception as ex:
            duration_ms = int((time.time() - start_time) * 1000)
            caught_exception = ex
            error_message = f"Сетевая ошибка: {str(ex)}"

        # Запись результатов
        delivery.finished_at = datetime.now(timezone.utc)
        delivery.duration_ms = duration_ms
        delivery.response_status = response_status
        delivery.response_headers = response_headers
        delivery.response_body = response_body
        delivery.error_message = error_message

        should_retry = False

        if is_success:
            delivery.status = DeliveryStatus.SUCCESS
            event.status = EventStatus.DELIVERED
            logger.info(
                "Webhook delivery successful",
                event_id=str(event.id),
                delivery_id=str(delivery.id),
                duration_ms=duration_ms,
            )
        else:
            delivery.status = DeliveryStatus.FAILED
            can_retry = is_status_retryable(response_status, caught_exception)
            max_retries = endpoint.max_retries if endpoint.max_retries is not None else settings.DEFAULT_MAX_RETRIES

            if can_retry and delivery.attempt_number <= max_retries:
                should_retry = True
                event.status = EventStatus.PROCESSING
                logger.warn(
                    "Webhook delivery failed, scheduling retry",
                    event_id=str(event.id),
                    attempt=delivery.attempt_number,
                    max_retries=max_retries,
                    error=error_message,
                )
            else:
                event.status = EventStatus.FAILED
                logger.error(
                    "Webhook delivery permanently failed",
                    event_id=str(event.id),
                    attempt=delivery.attempt_number,
                    error=error_message,
                )

        await db.flush()
        return delivery, should_retry
