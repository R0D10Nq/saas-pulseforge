import asyncio
import uuid
from typing import Optional
from celery import shared_task

from app.core.logging import get_logger, setup_logging
from app.db.session import AsyncSessionLocal
from app.services.delivery_service import DeliveryService

setup_logging()
logger = get_logger("celery_tasks")


async def _async_deliver(event_id_str: str, delivery_id_str: Optional[str] = None):
    event_id = uuid.UUID(event_id_str)
    delivery_id = uuid.UUID(delivery_id_str) if delivery_id_str else None

    async with AsyncSessionLocal() as db:
        delivery, should_retry = await DeliveryService.execute_delivery(
            db=db,
            event_id=event_id,
            delivery_id=delivery_id,
        )
        await db.commit()

        if should_retry and delivery:
            # Получаем задержку retry
            from app.models.event import Event
            from sqlalchemy import select
            from sqlalchemy.orm import selectinload

            stmt = select(Event).options(selectinload(Event.endpoint)).where(Event.id == event_id)
            ev = (await db.execute(stmt)).scalar_one_or_none()

            backoff = (ev.endpoint.retry_backoff_seconds if ev and ev.endpoint else 5)
            # Экспоненциальный backoff: backoff * 2^(attempt - 1)
            countdown = backoff * (2 ** (delivery.attempt_number - 1))

            logger.info(
                "Scheduling delivery retry task",
                event_id=event_id_str,
                attempt=delivery.attempt_number + 1,
                countdown=countdown,
            )
            deliver_event_task.apply_async(
                args=[event_id_str],
                countdown=countdown,
            )


@shared_task(name="events.deliver", bind=True, max_retries=0)
def deliver_event_task(self, event_id: str, delivery_id: Optional[str] = None):
    """Фоновая задача выполнения доставки события."""
    logger.info("Executing delivery task", event_id=event_id, delivery_id=delivery_id)
    try:
        asyncio.run(_async_deliver(event_id, delivery_id))
        return {"status": "completed", "event_id": event_id}
    except Exception as exc:
        logger.error("Error in deliver_event_task", event_id=event_id, error=str(exc))
        raise exc


@shared_task(name="events.retry", bind=True)
def retry_delivery_task(self, event_id: str):
    """Фоновая задача повторной попытки доставки."""
    return deliver_event_task(event_id)


@shared_task(name="analytics.aggregate")
def aggregate_analytics_task():
    """Фоновая периодическая агрегация аналитики (при необходимости)."""
    logger.info("Running scheduled analytics aggregation")
    return {"status": "ok"}
