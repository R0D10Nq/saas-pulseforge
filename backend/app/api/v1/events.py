import uuid
from datetime import datetime
from typing import Any, Optional
from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import (
    get_client_ip,
    require_workspace_access,
)
from app.core.rate_limit import check_rate_limit
from app.db.session import get_db
from app.models.delivery import Delivery
from app.models.event import EventStatus
from app.models.workspace import Workspace, WorkspaceMember, WorkspaceRole
from app.schemas.common import PaginatedResponse
from app.schemas.delivery import DeliveryOut
from app.schemas.event import (
    EventDetailOut,
    EventFilterParams,
    EventOut,
)
from app.services.event_service import EventService

router = APIRouter(prefix="/workspaces/{workspace_id}/events", tags=["События и Доставка"])


@router.get("", response_model=PaginatedResponse[EventOut])
async def list_events(
    page: int = Query(default=1, ge=1, description="Номер страницы"),
    page_size: int = Query(default=25, ge=1, le=100, description="Размер страницы"),
    status: Optional[EventStatus] = Query(default=None, description="Фильтр по статусу"),
    endpoint_id: Optional[uuid.UUID] = Query(default=None, description="Фильтр по эндпоинту"),
    project_id: Optional[uuid.UUID] = Query(default=None, description="Фильтр по проекту"),
    event_type: Optional[str] = Query(default=None, description="Фильтр по типу события"),
    date_from: Optional[datetime] = Query(default=None, description="Начальная дата (ISO)"),
    date_to: Optional[datetime] = Query(default=None, description="Конечная дата (ISO)"),
    search: Optional[str] = Query(default=None, description="Поиск по типу, ID или названию"),
    workspace_info: tuple[Workspace, WorkspaceMember] = Depends(
        require_workspace_access(WorkspaceRole.VIEWER)
    ),
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Получение списка событий с серверной пагинацией и фильтрами."""
    workspace, _ = workspace_info
    filter_params = EventFilterParams(
        status=status,
        endpoint_id=endpoint_id,
        project_id=project_id,
        event_type=event_type,
        date_from=date_from,
        date_to=date_to,
        search=search,
    )
    items, total = await EventService.list_workspace_events(
        db=db,
        workspace_id=workspace.id,
        params=filter_params,
        page=page,
        page_size=page_size,
    )
    total_pages = (total + page_size - 1) // page_size if total > 0 else 1

    return PaginatedResponse[EventOut](
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.get("/{event_id}", response_model=EventDetailOut)
async def get_event(
    event_id: uuid.UUID,
    workspace_info: tuple[Workspace, WorkspaceMember] = Depends(
        require_workspace_access(WorkspaceRole.VIEWER)
    ),
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Получение детальной информации о событии, заголовках, теле и истории доставок."""
    workspace, _ = workspace_info
    return await EventService.get_event_detail(
        db=db,
        workspace_id=workspace.id,
        event_id=event_id,
    )


@router.post("/{event_id}/replay", response_model=DeliveryOut, status_code=status.HTTP_202_ACCEPTED)
async def replay_event(
    request: Request,
    event_id: uuid.UUID,
    workspace_info: tuple[Workspace, WorkspaceMember] = Depends(
        require_workspace_access(WorkspaceRole.MEMBER)
    ),
    db: AsyncSession = Depends(get_db),
) -> Any:
    """
    Повторная отправка события (Replay).
    Создает новую попытку доставки, фиксирует действие в журнале аудита
    и ставит задачу в очередь Celery.
    """
    workspace, member = workspace_info
    ip = get_client_ip(request)

    await check_rate_limit(
        f"replay:{workspace.id}",
        max_requests=60,
        window_seconds=60,
    )

    delivery = await EventService.replay_event(
        db=db,
        workspace_id=workspace.id,
        user_id=member.user_id,
        event_id=event_id,
        ip_address=ip,
    )
    return delivery
