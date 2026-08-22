from typing import Any
from fastapi import APIRouter, Depends, Header, Path, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_client_ip
from app.core.config import settings
from app.core.errors import ErrorCode, PulseForgeException
from app.core.rate_limit import check_rate_limit
from app.db.session import get_db
from app.schemas.event import IngestResponse
from app.services.event_service import EventService

router = APIRouter(tags=["Прием вебхуков (Ingestion)"])


@router.post(
    "/ingest/{public_key}",
    response_model=IngestResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def ingest_webhook(
    request: Request,
    public_key: str = Path(..., description="Публичный ключ эндпоинта"),
    content_type: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db),
) -> Any:
    """
    Высокопроизводительный прием входящего вебхука:
    - Проверка размера тела (максимум 1 МБ)
    - Rate limit по ключу эндпоинта
    - Сохранение события со статусом RECEIVED
    - Немедленный возврат HTTP 202 Accepted
    - Запуск фоновой доставки через Celery
    """
    # Rate limit по public_key
    await check_rate_limit(
        f"ingest:{public_key}",
        max_requests=settings.RATE_LIMIT_INGEST_PER_MINUTE,
        window_seconds=60,
    )

    # Проверка размера тела
    body = await request.body()
    if len(body) > settings.MAX_WEBHOOK_BODY_SIZE:
        raise PulseForgeException(
            code=ErrorCode.PAYLOAD_TOO_LARGE,
            message=f"Размер тела запроса ({len(body)} байт) превышает лимит ({settings.MAX_WEBHOOK_BODY_SIZE} байт)",
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
        )

    client_ip = get_client_ip(request)
    headers_dict = dict(request.headers)

    event = await EventService.ingest_event(
        db=db,
        public_key=public_key,
        raw_body=body,
        headers=headers_dict,
        method=request.method,
        content_type=content_type,
        source_ip=client_ip,
    )

    return IngestResponse(
        event_id=event.id,
        status="accepted",
        message="Событие успешно принято в обработку",
    )
