import uuid
from typing import Annotated, Callable, Optional
from fastapi import Depends, Header, HTTPException, Path, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.errors import ErrorCode, PulseForgeException
from app.core.security import decode_token
from app.db.session import get_db
from app.models.endpoint import Endpoint
from app.models.project import Project
from app.models.user import User
from app.models.workspace import Workspace, WorkspaceMember, WorkspaceRole

security_bearer = HTTPBearer(auto_error=False)


async def get_current_user(
    auth: Optional[HTTPAuthorizationCredentials] = Depends(security_bearer),
    db: AsyncSession = Depends(get_db),
) -> User:
    """Получение текущего аутентифицированного пользователя по JWT токену."""
    if not auth or not auth.credentials:
        raise PulseForgeException(
            code=ErrorCode.UNAUTHORIZED,
            message="Требуется авторизация",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    payload = decode_token(auth.credentials, expected_type="access")
    user_id_str = payload.get("sub")
    if not user_id_str:
        raise PulseForgeException(
            code=ErrorCode.UNAUTHORIZED,
            message="Некорректный токен",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    try:
        user_id = uuid.UUID(user_id_str)
    except ValueError:
        raise PulseForgeException(
            code=ErrorCode.UNAUTHORIZED,
            message="Некорректный идентификатор пользователя в токене",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    stmt = select(User).where(User.id == user_id, User.is_active.is_(True))
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()

    if not user:
        raise PulseForgeException(
            code=ErrorCode.USER_NOT_FOUND,
            message="Пользователь не найден или заблокирован",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    return user


def require_workspace_access(required_role: WorkspaceRole = WorkspaceRole.VIEWER) -> Callable:
    """
    Фабрика зависимостей: проверяет членство пользователя в рабочем пространстве
    и соответствие роли минимально требуемой.
    """
    async def _workspace_dep(
        workspace_id: uuid.UUID = Path(...),
        current_user: User = Depends(get_current_user),
        db: AsyncSession = Depends(get_db),
    ) -> tuple[Workspace, WorkspaceMember]:
        stmt = (
            select(WorkspaceMember)
            .options(selectinload(WorkspaceMember.workspace))
            .where(
                WorkspaceMember.workspace_id == workspace_id,
                WorkspaceMember.user_id == current_user.id,
            )
        )
        result = await db.execute(stmt)
        member = result.scalar_one_or_none()

        if not member or not member.workspace:
            raise PulseForgeException(
                code=ErrorCode.WORKSPACE_NOT_FOUND,
                message="Рабочее пространство не найдено или у вас нет к нему доступа",
                status_code=status.HTTP_404_NOT_FOUND,
            )

        if not member.role.has_permission_for(required_role):
            raise PulseForgeException(
                code=ErrorCode.FORBIDDEN,
                message=f"Недостаточно прав. Требуется роль не ниже {required_role.value}",
                status_code=status.HTTP_403_FORBIDDEN,
            )

        return member.workspace, member

    return _workspace_dep


def require_project_access(required_role: WorkspaceRole = WorkspaceRole.VIEWER) -> Callable:
    """
    Фабрика зависимостей: проверяет доступ к проекту в рамках пространства.
    """
    async def _project_dep(
        project_id: uuid.UUID = Path(...),
        workspace_info: tuple[Workspace, WorkspaceMember] = Depends(
            require_workspace_access(required_role)
        ),
        db: AsyncSession = Depends(get_db),
    ) -> tuple[Project, Workspace, WorkspaceMember]:
        workspace, member = workspace_info
        stmt = select(Project).where(
            Project.id == project_id,
            Project.workspace_id == workspace.id,
            Project.is_deleted.is_(False),
        )
        result = await db.execute(stmt)
        project = result.scalar_one_or_none()

        if not project:
            raise PulseForgeException(
                code=ErrorCode.PROJECT_NOT_FOUND,
                message="Проект не найден в данном рабочем пространстве",
                status_code=status.HTTP_404_NOT_FOUND,
            )

        return project, workspace, member

    return _project_dep


def require_endpoint_access(required_role: WorkspaceRole = WorkspaceRole.VIEWER) -> Callable:
    """
    Фабрика зависимостей: проверяет доступ к эндпоинту в рамках проекта и пространства.
    """
    async def _endpoint_dep(
        endpoint_id: uuid.UUID = Path(...),
        project_info: tuple[Project, Workspace, WorkspaceMember] = Depends(
            require_project_access(required_role)
        ),
        db: AsyncSession = Depends(get_db),
    ) -> tuple[Endpoint, Project, Workspace, WorkspaceMember]:
        project, workspace, member = project_info
        stmt = select(Endpoint).where(
            Endpoint.id == endpoint_id,
            Endpoint.project_id == project.id,
            Endpoint.is_deleted.is_(False),
        )
        result = await db.execute(stmt)
        endpoint = result.scalar_one_or_none()

        if not endpoint:
            raise PulseForgeException(
                code=ErrorCode.ENDPOINT_NOT_FOUND,
                message="Эндпоинт не найден в данном проекте",
                status_code=status.HTTP_404_NOT_FOUND,
            )

        return endpoint, project, workspace, member

    return _endpoint_dep


def get_client_ip(request: Request) -> str:
    """Извлечение реального IP клиента из заголовков или сокета."""
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    real_ip = request.headers.get("X-Real-IP")
    if real_ip:
        return real_ip.strip()
    return request.client.host if request.client else "127.0.0.1"
