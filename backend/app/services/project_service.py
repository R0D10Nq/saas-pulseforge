import uuid
from typing import List
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit_log import AuditAction
from app.models.endpoint import Endpoint
from app.models.project import Project
from app.schemas.project import ProjectCreate, ProjectOut, ProjectUpdate
from app.services.audit_service import AuditService
from app.services.auth_service import slugify


class ProjectService:
    @staticmethod
    async def list_projects(
        db: AsyncSession,
        workspace_id: uuid.UUID,
    ) -> List[ProjectOut]:
        """Список проектов рабочего пространства с количеством эндпоинтов."""
        stmt = (
            select(
                Project,
                func.count(Endpoint.id).label("endpoints_count"),
            )
            .outerjoin(
                Endpoint,
                (Endpoint.project_id == Project.id) & (Endpoint.is_deleted.is_(False)),
            )
            .where(
                Project.workspace_id == workspace_id,
                Project.is_deleted.is_(False),
            )
            .group_by(Project.id)
            .order_by(Project.created_at.asc())
        )
        result = await db.execute(stmt)
        rows = result.all()

        return [
            ProjectOut(
                id=prj.id,
                workspace_id=prj.workspace_id,
                name=prj.name,
                slug=prj.slug,
                description=prj.description,
                is_active=prj.is_active,
                retention_days=prj.retention_days,
                created_at=prj.created_at,
                updated_at=prj.updated_at,
                endpoints_count=ep_count,
            )
            for prj, ep_count in rows
        ]

    @staticmethod
    async def create_project(
        db: AsyncSession,
        workspace_id: uuid.UUID,
        user_id: uuid.UUID,
        data: ProjectCreate,
        ip_address: str | None = None,
    ) -> Project:
        """Создание проекта."""
        base_slug = slugify(data.slug or data.name)
        unique_slug = f"{base_slug}-{uuid.uuid4().hex[:6]}"

        project = Project(
            workspace_id=workspace_id,
            name=data.name,
            slug=unique_slug,
            description=data.description,
            is_active=data.is_active,
            retention_days=data.retention_days,
        )
        db.add(project)
        await db.flush()

        await AuditService.log_action(
            db=db,
            workspace_id=workspace_id,
            user_id=user_id,
            action=AuditAction.PROJECT_CREATED,
            entity_type="Project",
            entity_id=str(project.id),
            metadata={"name": project.name, "slug": project.slug},
            ip_address=ip_address,
        )
        return project

    @staticmethod
    async def update_project(
        db: AsyncSession,
        project: Project,
        user_id: uuid.UUID,
        data: ProjectUpdate,
        ip_address: str | None = None,
    ) -> Project:
        """Обновление параметров проекта."""
        if data.name is not None:
            project.name = data.name
        if data.description is not None:
            project.description = data.description
        if data.is_active is not None:
            project.is_active = data.is_active
        if data.retention_days is not None:
            project.retention_days = data.retention_days

        await db.flush()

        await AuditService.log_action(
            db=db,
            workspace_id=project.workspace_id,
            user_id=user_id,
            action=AuditAction.PROJECT_UPDATED,
            entity_type="Project",
            entity_id=str(project.id),
            metadata={"name": project.name, "is_active": project.is_active},
            ip_address=ip_address,
        )
        return project

    @staticmethod
    async def delete_project(
        db: AsyncSession,
        project: Project,
        user_id: uuid.UUID,
        ip_address: str | None = None,
    ) -> None:
        """Мягкое удаление проекта (soft delete)."""
        project.is_deleted = True
        await db.flush()

        await AuditService.log_action(
            db=db,
            workspace_id=project.workspace_id,
            user_id=user_id,
            action=AuditAction.PROJECT_DELETED,
            entity_type="Project",
            entity_id=str(project.id),
            metadata={"name": project.name},
            ip_address=ip_address,
        )
