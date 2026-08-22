import uuid
from typing import Any
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_workspace_access
from app.core.errors import ErrorCode, PulseForgeException
from app.db.session import get_db
from app.models.delivery import Delivery
from app.models.endpoint import Endpoint
from app.models.event import Event
from app.models.project import Project
from app.models.workspace import Workspace, WorkspaceMember, WorkspaceRole
from app.schemas.delivery import DeliveryOut

router = APIRouter(tags=["Доставки"])


@router.get(
    "/workspaces/{workspace_id}/deliveries/{delivery_id}",
    response_model=DeliveryOut,
)
async def get_delivery(
    delivery_id: uuid.UUID,
    workspace_info: tuple[Workspace, WorkspaceMember] = Depends(
        require_workspace_access(WorkspaceRole.VIEWER)
    ),
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Получение детальной информации о попытке доставки с проверкой изоляции пространства."""
    workspace, _ = workspace_info

    stmt = (
        select(Delivery)
        .join(Event, Event.id == Delivery.event_id)
        .join(Endpoint, Endpoint.id == Event.endpoint_id)
        .join(Project, Project.id == Endpoint.project_id)
        .where(
            Delivery.id == delivery_id,
            Project.workspace_id == workspace.id,
        )
    )
    result = await db.execute(stmt)
    delivery = result.scalar_one_or_none()

    if not delivery:
        raise PulseForgeException(
            code=ErrorCode.DELIVERY_NOT_FOUND,
            message="Запись о доставке не найдена в данном рабочем пространстве",
            status_code=404,
        )

    return delivery
