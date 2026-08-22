import uuid
from typing import List
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.errors import ErrorCode, PulseForgeException
from app.core.security import hash_password
from app.models.audit_log import AuditAction
from app.models.project import Project
from app.models.user import User
from app.models.workspace import Workspace, WorkspaceMember, WorkspaceRole
from app.schemas.workspace import (
    MemberCreate,
    MemberUpdate,
    WorkspaceCreate,
    WorkspaceOut,
    WorkspaceUpdate,
)
from app.services.audit_service import AuditService
from app.services.auth_service import slugify


class WorkspaceService:
    @staticmethod
    async def get_user_workspaces(
        db: AsyncSession,
        user_id: uuid.UUID,
    ) -> List[WorkspaceOut]:
        """Получение списка рабочих пространств текущего пользователя."""
        stmt = (
            select(
                Workspace,
                WorkspaceMember.role,
                func.count(Project.id).label("projects_count"),
            )
            .join(WorkspaceMember, WorkspaceMember.workspace_id == Workspace.id)
            .outerjoin(
                Project,
                (Project.workspace_id == Workspace.id) & (Project.is_deleted.is_(False)),
            )
            .where(WorkspaceMember.user_id == user_id)
            .group_by(Workspace.id, WorkspaceMember.role)
            .order_by(Workspace.created_at.asc())
        )
        result = await db.execute(stmt)
        rows = result.all()

        output = []
        for ws, role, prj_count in rows:
            # Get members count
            m_stmt = select(func.count(WorkspaceMember.id)).where(
                WorkspaceMember.workspace_id == ws.id
            )
            m_count = (await db.execute(m_stmt)).scalar() or 0

            output.append(
                WorkspaceOut(
                    id=ws.id,
                    name=ws.name,
                    slug=ws.slug,
                    retention_days=ws.retention_days,
                    created_at=ws.created_at,
                    updated_at=ws.updated_at,
                    role=role,
                    members_count=m_count,
                    projects_count=prj_count,
                )
            )
        return output

    @staticmethod
    async def create_workspace(
        db: AsyncSession,
        user_id: uuid.UUID,
        data: WorkspaceCreate,
        ip_address: str | None = None,
    ) -> Workspace:
        """Создание нового рабочего пространства."""
        base_slug = slugify(data.slug or data.name)
        unique_slug = f"{base_slug}-{uuid.uuid4().hex[:6]}"

        ws = Workspace(
            name=data.name,
            slug=unique_slug,
            retention_days=30,
        )
        db.add(ws)
        await db.flush()

        member = WorkspaceMember(
            workspace_id=ws.id,
            user_id=user_id,
            role=WorkspaceRole.OWNER,
        )
        db.add(member)
        await db.flush()

        await AuditService.log_action(
            db=db,
            workspace_id=ws.id,
            user_id=user_id,
            action=AuditAction.WORKSPACE_CREATED,
            entity_type="Workspace",
            entity_id=str(ws.id),
            metadata={"name": ws.name, "slug": ws.slug},
            ip_address=ip_address,
        )
        return ws

    @staticmethod
    async def update_workspace(
        db: AsyncSession,
        workspace: Workspace,
        user_id: uuid.UUID,
        data: WorkspaceUpdate,
        ip_address: str | None = None,
    ) -> Workspace:
        """Обновление настроек рабочего пространства."""
        if data.name is not None:
            workspace.name = data.name
        if data.retention_days is not None:
            workspace.retention_days = data.retention_days

        await db.flush()

        await AuditService.log_action(
            db=db,
            workspace_id=workspace.id,
            user_id=user_id,
            action=AuditAction.WORKSPACE_UPDATED,
            entity_type="Workspace",
            entity_id=str(workspace.id),
            metadata={"name": workspace.name, "retention_days": workspace.retention_days},
            ip_address=ip_address,
        )
        return workspace

    @staticmethod
    async def delete_workspace(
        db: AsyncSession,
        workspace: Workspace,
        user_id: uuid.UUID,
        ip_address: str | None = None,
    ) -> None:
        """Удаление рабочего пространства (только OWNER)."""
        await db.delete(workspace)
        await db.flush()

    @staticmethod
    async def list_members(
        db: AsyncSession,
        workspace_id: uuid.UUID,
    ) -> List[WorkspaceMember]:
        """Получение списка участников пространства."""
        stmt = (
            select(WorkspaceMember)
            .options(selectinload(WorkspaceMember.user))
            .where(WorkspaceMember.workspace_id == workspace_id)
            .order_by(WorkspaceMember.created_at.asc())
        )
        result = await db.execute(stmt)
        return list(result.scalars().all())

    @staticmethod
    async def add_or_invite_member(
        db: AsyncSession,
        workspace_id: uuid.UUID,
        acting_user_id: uuid.UUID,
        data: MemberCreate,
        ip_address: str | None = None,
    ) -> WorkspaceMember:
        """Добавление участника в рабочее пространство."""
        email_clean = data.email.lower().strip()

        # Ищем пользователя по email
        stmt = select(User).where(User.email == email_clean)
        result = await db.execute(stmt)
        user = result.scalar_one_or_none()

        if not user:
            # Создаем аккаунт по приглашению
            temp_password = f"InvitedUser_{uuid.uuid4().hex[:12]}!"
            user = User(
                email=email_clean,
                password_hash=hash_password(temp_password),
                first_name=email_clean.split("@")[0],
                last_name="",
                is_active=True,
            )
            db.add(user)
            await db.flush()

        # Проверка, не является ли пользователь уже участником
        check_stmt = select(WorkspaceMember).where(
            WorkspaceMember.workspace_id == workspace_id,
            WorkspaceMember.user_id == user.id,
        )
        existing = (await db.execute(check_stmt)).scalar_one_or_none()
        if existing:
            raise PulseForgeException(
                code=ErrorCode.VALIDATION_ERROR,
                message="Пользователь уже является участником данного пространства",
                status_code=400,
            )

        member = WorkspaceMember(
            workspace_id=workspace_id,
            user_id=user.id,
            role=data.role,
        )
        member.user = user
        db.add(member)
        await db.flush()

        await AuditService.log_action(
            db=db,
            workspace_id=workspace_id,
            user_id=acting_user_id,
            action=AuditAction.MEMBER_INVITED,
            entity_type="WorkspaceMember",
            entity_id=str(member.id),
            metadata={"email": user.email, "role": data.role.value},
            ip_address=ip_address,
        )
        return member

    @staticmethod
    async def update_member_role(
        db: AsyncSession,
        workspace_id: uuid.UUID,
        target_user_id: uuid.UUID,
        acting_user_id: uuid.UUID,
        acting_user_role: WorkspaceRole,
        data: MemberUpdate,
        ip_address: str | None = None,
    ) -> WorkspaceMember:
        """Изменение роли участника с защитой последнего OWNER."""
        stmt = (
            select(WorkspaceMember)
            .options(selectinload(WorkspaceMember.user))
            .where(
                WorkspaceMember.workspace_id == workspace_id,
                WorkspaceMember.user_id == target_user_id,
            )
        )
        member = (await db.execute(stmt)).scalar_one_or_none()
        if not member:
            raise PulseForgeException(
                code=ErrorCode.MEMBER_NOT_FOUND,
                message="Участник не найден",
                status_code=404,
            )

        # Нельзя изменять роли пользователей с правами выше своих
        if WorkspaceRole.get_hierarchy_level(member.role) > WorkspaceRole.get_hierarchy_level(acting_user_role):
            raise PulseForgeException(
                code=ErrorCode.FORBIDDEN,
                message="Нельзя изменять роль участника с правами выше ваших",
                status_code=403,
            )

        # Если понижаем OWNER, проверяем, что это не последний OWNER
        if member.role == WorkspaceRole.OWNER and data.role != WorkspaceRole.OWNER:
            owners_stmt = select(func.count(WorkspaceMember.id)).where(
                WorkspaceMember.workspace_id == workspace_id,
                WorkspaceMember.role == WorkspaceRole.OWNER,
            )
            owners_count = (await db.execute(owners_stmt)).scalar() or 0
            if owners_count <= 1:
                raise PulseForgeException(
                    code=ErrorCode.LAST_OWNER_CANNOT_BE_REMOVED,
                    message="Невозможно изменить роль последнего владельца пространства",
                    status_code=400,
                )

        old_role = member.role
        member.role = data.role
        await db.flush()

        await AuditService.log_action(
            db=db,
            workspace_id=workspace_id,
            user_id=acting_user_id,
            action=AuditAction.MEMBER_ROLE_CHANGED,
            entity_type="WorkspaceMember",
            entity_id=str(member.id),
            metadata={"user_id": str(target_user_id), "old_role": old_role.value, "new_role": data.role.value},
            ip_address=ip_address,
        )
        return member

    @staticmethod
    async def remove_member(
        db: AsyncSession,
        workspace_id: uuid.UUID,
        target_user_id: uuid.UUID,
        acting_user_id: uuid.UUID,
        acting_user_role: WorkspaceRole,
        ip_address: str | None = None,
    ) -> None:
        """Удаление участника из рабочего пространства."""
        stmt = select(WorkspaceMember).where(
            WorkspaceMember.workspace_id == workspace_id,
            WorkspaceMember.user_id == target_user_id,
        )
        member = (await db.execute(stmt)).scalar_one_or_none()
        if not member:
            raise PulseForgeException(
                code=ErrorCode.MEMBER_NOT_FOUND,
                message="Участник не найден",
                status_code=404,
            )

        # Проверка прав: нельзя удалять участника с ролью выше своей (если не сам себя удаляет)
        if acting_user_id != target_user_id and WorkspaceRole.get_hierarchy_level(member.role) >= WorkspaceRole.get_hierarchy_level(acting_user_role):
            raise PulseForgeException(
                code=ErrorCode.FORBIDDEN,
                message="Недостаточно прав для удаления данного участника",
                status_code=403,
            )

        # Проверка последнего OWNER
        if member.role == WorkspaceRole.OWNER:
            owners_stmt = select(func.count(WorkspaceMember.id)).where(
                WorkspaceMember.workspace_id == workspace_id,
                WorkspaceMember.role == WorkspaceRole.OWNER,
            )
            owners_count = (await db.execute(owners_stmt)).scalar() or 0
            if owners_count <= 1:
                raise PulseForgeException(
                    code=ErrorCode.LAST_OWNER_CANNOT_BE_REMOVED,
                    message="Невозможно удалить последнего владельца рабочего пространства",
                    status_code=400,
                )

        await db.delete(member)
        await db.flush()

        await AuditService.log_action(
            db=db,
            workspace_id=workspace_id,
            user_id=acting_user_id,
            action=AuditAction.MEMBER_REMOVED,
            entity_type="WorkspaceMember",
            entity_id=str(member.id),
            metadata={"user_id": str(target_user_id)},
            ip_address=ip_address,
        )
