import uuid
from typing import Any, Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_workspace_access
from app.db.session import get_db
from app.models.workspace import Workspace, WorkspaceMember, WorkspaceRole
from app.schemas.analytics import AnalyticsOverview
from app.services.analytics_service import AnalyticsService

router = APIRouter(prefix="/workspaces/{workspace_id}/analytics", tags=["Аналитика и Мониторинг"])


@router.get("/overview", response_model=AnalyticsOverview)
async def get_analytics_overview(
    days: int = Query(default=7, ge=1, le=90, description="Период в днях (7, 30, 90)"),
    project_id: Optional[uuid.UUID] = Query(default=None, description="Фильтр по проекту"),
    endpoint_id: Optional[uuid.UUID] = Query(default=None, description="Фильтр по эндпоинту"),
    workspace_info: tuple[Workspace, WorkspaceMember] = Depends(
        require_workspace_access(WorkspaceRole.VIEWER)
    ),
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Получение сводных аналитических метрик, графиков и здоровья эндпоинтов."""
    workspace, _ = workspace_info
    return await AnalyticsService.get_overview(
        db=db,
        workspace_id=workspace.id,
        days=days,
        project_id=project_id,
        endpoint_id=endpoint_id,
    )
