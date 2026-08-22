import uuid
from typing import Any, List
from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_client_ip, get_current_user, require_workspace_access
from app.db.session import get_db
from app.models.user import User
from app.models.workspace import Workspace, WorkspaceMember, WorkspaceRole
from app.schemas.common import MessageResponse
from app.schemas.workspace import (
    MemberCreate,
    MemberUpdate,
    WorkspaceCreate,
    WorkspaceMemberOut,
    WorkspaceOut,
    WorkspaceUpdate,
)
from app.services.workspace_service import WorkspaceService

router = APIRouter(prefix="/workspaces", tags=["Рабочие пространства"])


@router.get("", response_model=List[WorkspaceOut])
async def list_user_workspaces(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Получение списка всех рабочих пространств, в которых состоит текущий пользователь."""
    return await WorkspaceService.get_user_workspaces(db=db, user_id=current_user.id)


@router.post("", response_model=WorkspaceOut, status_code=status.HTTP_201_CREATED)
async def create_workspace(
    request: Request,
    data: WorkspaceCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Создание нового рабочего пространства (пользователь становится OWNER)."""
    ip = get_client_ip(request)
    ws = await WorkspaceService.create_workspace(
        db=db,
        user_id=current_user.id,
        data=data,
        ip_address=ip,
    )
    return WorkspaceOut(
        id=ws.id,
        name=ws.name,
        slug=ws.slug,
        retention_days=ws.retention_days,
        created_at=ws.created_at,
        updated_at=ws.updated_at,
        role=WorkspaceRole.OWNER,
        members_count=1,
        projects_count=0,
    )


@router.get("/{workspace_id}", response_model=WorkspaceOut)
async def get_workspace(
    workspace_info: tuple[Workspace, WorkspaceMember] = Depends(
        require_workspace_access(WorkspaceRole.VIEWER)
    ),
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Получение информации о рабочем пространстве."""
    workspace, member = workspace_info
    workspaces = await WorkspaceService.get_user_workspaces(db=db, user_id=member.user_id)
    for ws in workspaces:
        if ws.id == workspace.id:
            return ws
    return WorkspaceOut(
        id=workspace.id,
        name=workspace.name,
        slug=workspace.slug,
        retention_days=workspace.retention_days,
        created_at=workspace.created_at,
        updated_at=workspace.updated_at,
        role=member.role,
    )


@router.put("/{workspace_id}", response_model=WorkspaceOut)
async def update_workspace(
    request: Request,
    data: WorkspaceUpdate,
    workspace_info: tuple[Workspace, WorkspaceMember] = Depends(
        require_workspace_access(WorkspaceRole.ADMIN)
    ),
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Обновление настроек рабочего пространства (требуется роль ADMIN или OWNER)."""
    workspace, member = workspace_info
    ip = get_client_ip(request)
    ws = await WorkspaceService.update_workspace(
        db=db,
        workspace=workspace,
        user_id=member.user_id,
        data=data,
        ip_address=ip,
    )
    return WorkspaceOut(
        id=ws.id,
        name=ws.name,
        slug=ws.slug,
        retention_days=ws.retention_days,
        created_at=ws.created_at,
        updated_at=ws.updated_at,
        role=member.role,
    )


@router.delete("/{workspace_id}", response_model=MessageResponse)
async def delete_workspace(
    request: Request,
    workspace_info: tuple[Workspace, WorkspaceMember] = Depends(
        require_workspace_access(WorkspaceRole.OWNER)
    ),
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Удаление рабочего пространства (доступно только владельцу OWNER)."""
    workspace, member = workspace_info
    ip = get_client_ip(request)
    await WorkspaceService.delete_workspace(
        db=db,
        workspace=workspace,
        user_id=member.user_id,
        ip_address=ip,
    )
    return MessageResponse(message="Рабочее пространство успешно удалено")


# --- Участники пространства (Members) ---


@router.get("/{workspace_id}/members", response_model=List[WorkspaceMemberOut])
async def list_members(
    workspace_info: tuple[Workspace, WorkspaceMember] = Depends(
        require_workspace_access(WorkspaceRole.VIEWER)
    ),
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Список участников рабочего пространства."""
    workspace, _ = workspace_info
    return await WorkspaceService.list_members(db=db, workspace_id=workspace.id)


@router.post("/{workspace_id}/members", response_model=WorkspaceMemberOut, status_code=status.HTTP_201_CREATED)
async def add_member(
    request: Request,
    data: MemberCreate,
    workspace_info: tuple[Workspace, WorkspaceMember] = Depends(
        require_workspace_access(WorkspaceRole.ADMIN)
    ),
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Добавление нового участника в рабочее пространство (требуется ADMIN или OWNER)."""
    workspace, member = workspace_info
    ip = get_client_ip(request)
    new_member = await WorkspaceService.add_or_invite_member(
        db=db,
        workspace_id=workspace.id,
        acting_user_id=member.user_id,
        data=data,
        ip_address=ip,
    )
    return new_member


@router.put("/{workspace_id}/members/{user_id}", response_model=WorkspaceMemberOut)
async def update_member_role(
    request: Request,
    user_id: uuid.UUID,
    data: MemberUpdate,
    workspace_info: tuple[Workspace, WorkspaceMember] = Depends(
        require_workspace_access(WorkspaceRole.ADMIN)
    ),
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Изменение роли участника (требуется ADMIN или OWNER, защита последнего OWNER)."""
    workspace, member = workspace_info
    ip = get_client_ip(request)
    updated = await WorkspaceService.update_member_role(
        db=db,
        workspace_id=workspace.id,
        target_user_id=user_id,
        acting_user_id=member.user_id,
        acting_user_role=member.role,
        data=data,
        ip_address=ip,
    )
    return updated


@router.delete("/{workspace_id}/members/{user_id}", response_model=MessageResponse)
async def remove_member(
    request: Request,
    user_id: uuid.UUID,
    workspace_info: tuple[Workspace, WorkspaceMember] = Depends(
        require_workspace_access(WorkspaceRole.ADMIN)
    ),
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Удаление участника из рабочего пространства."""
    workspace, member = workspace_info
    ip = get_client_ip(request)
    await WorkspaceService.remove_member(
        db=db,
        workspace_id=workspace.id,
        target_user_id=user_id,
        acting_user_id=member.user_id,
        acting_user_role=member.role,
        ip_address=ip,
    )
    return MessageResponse(message="Участник успешно удален из пространства")
