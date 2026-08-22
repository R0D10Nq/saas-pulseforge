import uuid
from typing import Any, List
from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.api.deps import (
    get_client_ip,
    require_endpoint_access,
    require_project_access,
    require_workspace_access,
)
from app.db.session import get_db
from app.models.endpoint import Endpoint
from app.models.project import Project
from app.models.workspace import Workspace, WorkspaceMember, WorkspaceRole
from app.schemas.common import MessageResponse
from app.schemas.endpoint import (
    EndpointCreate,
    EndpointCreatedOut,
    EndpointOut,
    EndpointUpdate,
)
from app.services.endpoint_service import EndpointService

router = APIRouter(tags=["Эндпоинты"])


@router.get(
    "/workspaces/{workspace_id}/endpoints",
    response_model=List[EndpointOut],
)
async def list_all_workspace_endpoints(
    workspace_info: tuple[Workspace, WorkspaceMember] = Depends(
        require_workspace_access(WorkspaceRole.VIEWER)
    ),
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Получение всех эндпоинтов во всех проектах рабочего пространства."""
    workspace, _ = workspace_info
    stmt = select(Project.id).where(
        Project.workspace_id == workspace.id,
        Project.is_deleted.is_(False),
    )
    prj_ids = list((await db.execute(stmt)).scalars().all())

    all_endpoints = []
    for pid in prj_ids:
        endpoints = await EndpointService.list_endpoints(db=db, project_id=pid)
        all_endpoints.extend(endpoints)
    return all_endpoints


@router.get(
    "/workspaces/{workspace_id}/projects/{project_id}/endpoints",
    response_model=List[EndpointOut],
)
async def list_endpoints(
    project_info: tuple[Project, Workspace, WorkspaceMember] = Depends(
        require_project_access(WorkspaceRole.VIEWER)
    ),
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Получение списка эндпоинтов конкретного проекта."""
    project, _, _ = project_info
    return await EndpointService.list_endpoints(db=db, project_id=project.id)


@router.post(
    "/workspaces/{workspace_id}/projects/{project_id}/endpoints",
    response_model=EndpointCreatedOut,
    status_code=status.HTTP_201_CREATED,
)
async def create_endpoint(
    request: Request,
    data: EndpointCreate,
    project_info: tuple[Project, Workspace, WorkspaceMember] = Depends(
        require_project_access(WorkspaceRole.MEMBER)
    ),
    db: AsyncSession = Depends(get_db),
) -> Any:
    """
    Создание нового эндпоинта.
    Внимание: секретный ключ подписи secret возвращается только в данном ответе!
    """
    project, workspace, member = project_info
    ip = get_client_ip(request)
    endpoint = await EndpointService.create_endpoint(
        db=db,
        workspace_id=workspace.id,
        project_id=project.id,
        user_id=member.user_id,
        data=data,
        ip_address=ip,
    )
    return EndpointCreatedOut(
        id=endpoint.id,
        project_id=endpoint.project_id,
        name=endpoint.name,
        public_key=endpoint.public_key,
        target_url=endpoint.target_url,
        secret=endpoint.secret,
        is_active=endpoint.is_active,
        timeout_seconds=endpoint.timeout_seconds,
        max_retries=endpoint.max_retries,
        retry_backoff_seconds=endpoint.retry_backoff_seconds,
        created_at=endpoint.created_at,
        updated_at=endpoint.updated_at,
        last_event_at=endpoint.last_event_at,
        events_count=0,
        success_rate=100.0,
        health_status="Healthy",
    )


@router.get(
    "/workspaces/{workspace_id}/projects/{project_id}/endpoints/{endpoint_id}",
    response_model=EndpointOut,
)
async def get_endpoint(
    endpoint_info: tuple[Endpoint, Project, Workspace, WorkspaceMember] = Depends(
        require_endpoint_access(WorkspaceRole.VIEWER)
    ),
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Получение информации об эндпоинте."""
    endpoint, project, _, _ = endpoint_info
    endpoints = await EndpointService.list_endpoints(db=db, project_id=project.id)
    for ep in endpoints:
        if ep.id == endpoint.id:
            return ep
    return EndpointOut(
        id=endpoint.id,
        project_id=endpoint.project_id,
        name=endpoint.name,
        public_key=endpoint.public_key,
        target_url=endpoint.target_url,
        is_active=endpoint.is_active,
        timeout_seconds=endpoint.timeout_seconds,
        max_retries=endpoint.max_retries,
        retry_backoff_seconds=endpoint.retry_backoff_seconds,
        created_at=endpoint.created_at,
        updated_at=endpoint.updated_at,
        last_event_at=endpoint.last_event_at,
    )


@router.put(
    "/workspaces/{workspace_id}/projects/{project_id}/endpoints/{endpoint_id}",
    response_model=EndpointOut,
)
async def update_endpoint(
    request: Request,
    data: EndpointUpdate,
    endpoint_info: tuple[Endpoint, Project, Workspace, WorkspaceMember] = Depends(
        require_endpoint_access(WorkspaceRole.MEMBER)
    ),
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Обновление параметров эндпоинта."""
    endpoint, project, workspace, member = endpoint_info
    ip = get_client_ip(request)
    updated = await EndpointService.update_endpoint(
        db=db,
        workspace_id=workspace.id,
        endpoint=endpoint,
        user_id=member.user_id,
        data=data,
        ip_address=ip,
    )
    endpoints = await EndpointService.list_endpoints(db=db, project_id=project.id)
    for ep in endpoints:
        if ep.id == updated.id:
            return ep
    return EndpointOut(
        id=updated.id,
        project_id=updated.project_id,
        name=updated.name,
        public_key=updated.public_key,
        target_url=updated.target_url,
        is_active=updated.is_active,
        timeout_seconds=updated.timeout_seconds,
        max_retries=updated.max_retries,
        retry_backoff_seconds=updated.retry_backoff_seconds,
        created_at=updated.created_at,
        updated_at=updated.updated_at,
        last_event_at=updated.last_event_at,
    )


@router.delete(
    "/workspaces/{workspace_id}/projects/{project_id}/endpoints/{endpoint_id}",
    response_model=MessageResponse,
)
async def delete_endpoint(
    request: Request,
    endpoint_info: tuple[Endpoint, Project, Workspace, WorkspaceMember] = Depends(
        require_endpoint_access(WorkspaceRole.MEMBER)
    ),
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Мягкое удаление эндпоинта."""
    endpoint, _, workspace, member = endpoint_info
    ip = get_client_ip(request)
    await EndpointService.delete_endpoint(
        db=db,
        workspace_id=workspace.id,
        endpoint=endpoint,
        user_id=member.user_id,
        ip_address=ip,
    )
    return MessageResponse(message="Эндпоинт успешно удален")
