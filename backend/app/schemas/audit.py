import uuid
from datetime import datetime
from typing import Any, Dict, Optional
from app.models.audit_log import AuditAction
from app.schemas.common import APIModel


class AuditLogOut(APIModel):
    id: uuid.UUID
    workspace_id: uuid.UUID
    user_id: Optional[uuid.UUID] = None
    user_email: Optional[str] = None
    action: AuditAction
    entity_type: str
    entity_id: Optional[str] = None
    metadata_json: Optional[Dict[str, Any]] = None
    ip_address: Optional[str] = None
    created_at: datetime
