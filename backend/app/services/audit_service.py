import uuid
from typing import Any, Dict, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.models.audit_log import AuditAction, AuditLog
from app.models.user import User


class AuditService:
    @staticmethod
    async def log_action(
        db: AsyncSession,
        workspace_id: uuid.UUID,
        action: AuditAction,
        entity_type: str,
        user_id: Optional[uuid.UUID] = None,
        entity_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        ip_address: Optional[str] = None,
    ) -> AuditLog:
        """Создание записи в журнале аудита."""
        log_entry = AuditLog(
            workspace_id=workspace_id,
            user_id=user_id,
            action=action,
            entity_type=entity_type,
            entity_id=str(entity_id) if entity_id else None,
            metadata_json=metadata or {},
            ip_address=ip_address,
        )
        db.add(log_entry)
        await db.flush()
        return log_entry

    @staticmethod
    async def get_workspace_logs(
        db: AsyncSession,
        workspace_id: uuid.UUID,
        limit: int = 100,
        offset: int = 0,
    ) -> list[AuditLog]:
        """Получение списка записей журнала аудита для рабочего пространства."""
        stmt = (
            select(AuditLog)
            .options(selectinload(AuditLog.user))
            .where(AuditLog.workspace_id == workspace_id)
            .order_by(AuditLog.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await db.execute(stmt)
        return list(result.scalars().all())
