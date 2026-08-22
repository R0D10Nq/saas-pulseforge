from typing import Any, List
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_workspace_access
from app.db.session import get_db
from app.models.workspace import Workspace, WorkspaceMember, WorkspaceRole
from app.schemas.audit import AuditLogOut
from app.services.audit_service import AuditService

router = APIRouter(prefix="/workspaces/{workspace_id}/audit-logs", tags=["Журнал аудита"])


@router.get("", response_model=List[AuditLogOut])
async def list_audit_logs(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    workspace_info: tuple[Workspace, WorkspaceMember] = Depends(
        require_workspace_access(WorkspaceRole.VIEWER)
    ),
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Получение журнала аудита действий пользователей в рабочем пространстве."""
    workspace, _ = workspace_info
    logs = await AuditService.get_workspace_logs(
        db=db,
        workspace_id=workspace.id,
        limit=limit,
        offset=offset,
    )
    return [
        AuditLogOut(
            id=log.id,
            workspace_id=log.workspace_id,
            user_id=log.user_id,
            user_email=log.user.email if log.user else None,
            action=log.action,
            entity_type=log.entity_type,
            entity_id=log.entity_id,
            metadata_json=log.metadata_json,
            ip_address=log.ip_address,
            created_at=log.created_at,
        )
        for log in logs
    ]
