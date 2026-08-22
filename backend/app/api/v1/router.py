from fastapi import APIRouter

from app.api.v1.analytics import router as analytics_router
from app.api.v1.audit import router as audit_router
from app.api.v1.auth import router as auth_router
from app.api.v1.deliveries import router as deliveries_router
from app.api.v1.endpoints import router as endpoints_router
from app.api.v1.events import router as events_router
from app.api.v1.ingest import router as ingest_router
from app.api.v1.projects import router as projects_router
from app.api.v1.workspaces import router as workspaces_router

api_v1_router = APIRouter()

api_v1_router.include_router(auth_router)
api_v1_router.include_router(workspaces_router)
api_v1_router.include_router(projects_router)
api_v1_router.include_router(endpoints_router)
api_v1_router.include_router(events_router)
api_v1_router.include_router(deliveries_router)
api_v1_router.include_router(analytics_router)
api_v1_router.include_router(audit_router)
api_v1_router.include_router(ingest_router)
