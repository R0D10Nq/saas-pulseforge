import time
import uuid
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, Response, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import redis.asyncio as aioredis
from sqlalchemy import text

from app.api.v1.router import api_v1_router
from app.core.config import settings
from app.core.errors import (
    PulseForgeException,
    generic_exception_handler,
    pulseforge_exception_handler,
    validation_exception_handler,
)
from app.core.logging import get_logger, setup_logging
from app.db.session import async_engine

setup_logging()
logger = get_logger("main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting PulseForge Application", env=settings.APP_ENV)
    yield
    logger.info("Shutting down PulseForge Application")
    await async_engine.dispose()


app = FastAPI(
    title="PulseForge API",
    description="Multi-tenant SaaS платформа для приема, валидации, надежной доставки, повтора и мониторинга вебхуков.",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS if isinstance(settings.CORS_ORIGINS, list) else ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request ID & Logging Middleware
@app.middleware("http")
async def request_middleware(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
    start_time = time.time()

    response: Response = await call_next(request)

    process_time_ms = int((time.time() - start_time) * 1000)
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Process-Time"] = f"{process_time_ms}ms"

    if not request.url.path.startswith("/health"):
        logger.info(
            "HTTP Request",
            method=request.method,
            path=request.url.path,
            status_code=response.status_code,
            duration_ms=process_time_ms,
            request_id=request_id,
        )

    return response


# Register Exception Handlers
app.add_exception_handler(PulseForgeException, pulseforge_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(Exception, generic_exception_handler)


# Health Check Endpoints
@app.get("/health", tags=["Проверка работоспособности"])
async def health_check():
    """Базовая проверка работоспособности процесса бэкенда."""
    return {"status": "ok", "app": settings.APP_NAME, "env": settings.APP_ENV}


@app.get("/health/ready", tags=["Проверка работоспособности"])
async def health_ready():
    """Комплексная проверка доступности зависимостей (PostgreSQL, Redis)."""
    db_ok = False
    redis_ok = False
    details = {}

    # Check Database
    try:
        async with async_engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
            db_ok = True
            details["database"] = "healthy"
    except Exception as ex:
        details["database"] = f"unhealthy: {str(ex)}"

    # Check Redis
    try:
        r = aioredis.from_url(settings.REDIS_URL, socket_connect_timeout=2)
        await r.ping()
        await r.aclose()
        redis_ok = True
        details["redis"] = "healthy"
    except Exception as ex:
        details["redis"] = f"unhealthy: {str(ex)}"

    all_healthy = db_ok and redis_ok
    status_code = status.HTTP_200_OK if all_healthy else status.HTTP_503_SERVICE_UNAVAILABLE

    return JSONResponse(
        status_code=status_code,
        content={
            "status": "ready" if all_healthy else "degraded",
            "dependencies": details,
        },
    )


# Include API v1 routes
app.include_router(api_v1_router, prefix="/api/v1")
