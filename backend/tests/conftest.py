import asyncio
from typing import AsyncGenerator
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import StaticPool

from app.core.config import settings
from app.core.security import create_access_token, hash_password
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models.endpoint import Endpoint
from app.models.project import Project
from app.models.user import User
from app.models.workspace import Workspace, WorkspaceMember, WorkspaceRole

# In-memory SQLite async engine for tests
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

test_async_engine = create_async_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

TestingSessionLocal = async_sessionmaker(
    bind=test_async_engine,
    class_=AsyncSession,
    autocommit=False,
    autoflush=False,
    expire_on_commit=False,
)


@pytest.fixture(scope="session", autouse=True)
def configure_test_settings():
    """Разрешаем приватные IP в тестовом окружении."""
    settings.ALLOW_PRIVATE_IPS_FOR_TESTS = True


@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for each test case."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(autouse=True)
async def init_test_db():
    """Инициализация схемы БД перед каждым тестом."""
    async with test_async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    """Сессия БД для тестов."""
    async with TestingSessionLocal() as session:
        yield session


@pytest.fixture
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """Асинхронный HTTP клиент для тестирования FastAPI приложения."""
    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac

    app.dependency_overrides.clear()


@pytest.fixture
async def test_user(db_session: AsyncSession) -> User:
    """Фикстура тестового пользователя (Владелец)."""
    user = User(
        email="owner@test.com",
        password_hash=hash_password("Password123!"),
        first_name="Тест",
        last_name="Владелец",
        is_active=True,
    )
    db_session.add(user)
    await db_session.flush()
    return user


@pytest.fixture
def auth_headers(test_user: User) -> dict[str, str]:
    """Заголовки авторизации для test_user."""
    token = create_access_token(
        subject=str(test_user.id),
        extra_claims={"email": test_user.email},
    )
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
async def test_workspace(db_session: AsyncSession, test_user: User) -> Workspace:
    """Фикстура тестового рабочего пространства с владельцем."""
    ws = Workspace(
        name="Тестовый воркспейс",
        slug="test-workspace",
        retention_days=30,
    )
    db_session.add(ws)
    await db_session.flush()

    member = WorkspaceMember(
        workspace_id=ws.id,
        user_id=test_user.id,
        role=WorkspaceRole.OWNER,
    )
    db_session.add(member)
    await db_session.flush()
    return ws


@pytest.fixture
async def test_project(db_session: AsyncSession, test_workspace: Workspace) -> Project:
    """Фикстура тестового проекта."""
    project = Project(
        workspace_id=test_workspace.id,
        name="Тестовый проект",
        slug="test-project",
        description="Описание проекта для тестов",
        is_active=True,
    )
    db_session.add(project)
    await db_session.flush()
    return project


@pytest.fixture
async def test_endpoint(db_session: AsyncSession, test_project: Project) -> Endpoint:
    """Фикстура тестового эндпоинта."""
    endpoint = Endpoint(
        project_id=test_project.id,
        name="Тестовый эндпоинт",
        public_key="pk_test_1234567890abcdef",
        target_url="http://mock-target:8080/webhook",
        secret="whsec_test_secret_key_123",
        is_active=True,
        timeout_seconds=5,
        max_retries=2,
        retry_backoff_seconds=1,
    )
    db_session.add(endpoint)
    await db_session.flush()
    return endpoint
