import uuid
from typing import Any, List
from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import (
    get_client_ip,
    require_project_access,
    require_workspace_access,
)
from app.db.session import get_db
from app.models.project import Project
from app.models.workspace import Workspace, WorkspaceMember, WorkspaceRole
from app.schemas.common import MessageResponse
from app.schemas.project import ProjectCreate, ProjectOut, ProjectUpdate
from app.services.project_service import ProjectService

router = APIRouter(prefix="/workspaces/{workspace_id}/projects", tags=["Проекты"])


@router.get("", response_model=List[ProjectOut])
async def list_projects(
    workspace_info: tuple[Workspace, WorkspaceMember] = Depends(
        require_workspace_access(WorkspaceRole.VIEWER)
    ),
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Получение списка проектов рабочего пространства."""
    workspace, _ = workspace_info
    return await ProjectService.list_projects(db=db, workspace_id=workspace.id)


@router.post("", response_model=ProjectOut, status_code=status.HTTP_201_CREATED)
async def create_project(
    request: Request,
    data: ProjectCreate,
    workspace_info: tuple[Workspace, WorkspaceMember] = Depends(
        require_workspace_access(WorkspaceRole.MEMBER)
    ),
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Создание нового проекта в рабочем пространстве."""
    workspace, member = workspace_info
    ip = get_client_ip(request)
    prj = await ProjectService.create_project(
        db=db,
        workspace_id=workspace.id,
        user_id=member.user_id,
        data=data,
        ip_address=ip,
    )
    return ProjectOut(
        id=prj.id,
        workspace_id=prj.workspace_id,
        name=prj.name,
        slug=prj.slug,
        description=prj.description,
        is_active=prj.is_active,
        retention_days=prj.retention_days,
        created_at=prj.created_at,
        updated_at=prj.updated_at,
        endpoints_count=0,
    )


@router.get("/{project_id}", response_model=ProjectOut)
async def get_project(
    project_info: tuple[Project, Workspace, WorkspaceMember] = Depends(
        require_project_access(WorkspaceRole.VIEWER)
    ),
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Получение информации о проекте."""
    project, workspace, _ = project_info
    projects = await ProjectService.list_projects(db=db, workspace_id=workspace.id)
    for p in projects:
        if p.id == project.id:
            return p
    return ProjectOut(
        id=project.id,
        workspace_id=project.workspace_id,
        name=project.name,
        slug=project.slug,
        description=project.description,
        is_active=project.is_active,
        retention_days=project.retention_days,
        created_at=project.created_at,
        updated_at=project.updated_at,
    )


@router.put("/{project_id}", response_model=ProjectOut)
async def update_project(
    request: Request,
    data: ProjectUpdate,
    project_info: tuple[Project, Workspace, WorkspaceMember] = Depends(
        require_project_access(WorkspaceRole.MEMBER)
    ),
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Обновление параметров проекта."""
    project, _, member = project_info
    ip = get_client_ip(request)
    prj = await ProjectService.update_project(
        db=db,
        project=project,
        user_id=member.user_id,
        data=data,
        ip_address=ip,
    )
    return ProjectOut(
        id=prj.id,
        workspace_id=prj.workspace_id,
        name=prj.name,
        slug=prj.slug,
        description=prj.description,
        is_active=prj.is_active,
        retention_days=prj.retention_days,
        created_at=prj.created_at,
        updated_at=prj.updated_at,
    )


@router.delete("/{project_id}", response_model=MessageResponse)
async def delete_project(
    request: Request,
    project_info: tuple[Project, Workspace, WorkspaceMember] = Depends(
        require_project_access(WorkspaceRole.ADMIN)
    ),
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Мягкое удаление проекта."""
    project, _, member = project_info
    ip = get_client_ip(request)
    await ProjectService.delete_project(
        db=db,
        project=project,
        user_id=member.user_id,
        ip_address=ip,
    )
    return MessageResponse(message="Проект успешно удален")
