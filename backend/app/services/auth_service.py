import re
import uuid
from datetime import datetime, timezone
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import settings
from app.core.errors import ErrorCode, PulseForgeException
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models.audit_log import AuditAction
from app.models.user import User
from app.models.workspace import Workspace, WorkspaceMember, WorkspaceRole
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse, UserProfile
from app.services.audit_service import AuditService


def slugify(text: str) -> str:
    """Генерация URL-безопасного слага."""
    text = text.lower().strip()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s_-]+", "-", text)
    text = re.sub(r"^-+|-+$", "", text)
    return text or f"ws-{uuid.uuid4().hex[:8]}"


class AuthService:
    @staticmethod
    async def register(
        db: AsyncSession,
        data: RegisterRequest,
        ip_address: str | None = None,
    ) -> tuple[User, Workspace, TokenResponse]:
        """Регистрация нового пользователя и создание его начального рабочего пространства."""
        # Проверка уникальности email
        stmt = select(User).where(User.email == data.email.lower().strip())
        result = await db.execute(stmt)
        if result.scalar_one_or_none():
            raise PulseForgeException(
                code=ErrorCode.EMAIL_ALREADY_EXISTS,
                message="Пользователь с таким адресом электронной почты уже зарегистрирован",
                status_code=400,
            )

        # Создание пользователя
        user = User(
            email=data.email.lower().strip(),
            password_hash=hash_password(data.password),
            first_name=data.first_name,
            last_name=data.last_name,
            is_active=True,
            last_login_at=datetime.now(timezone.utc),
        )
        db.add(user)
        await db.flush()

        # Создание начального рабочего пространства
        base_slug = slugify(data.workspace_name)
        unique_slug = f"{base_slug}-{uuid.uuid4().hex[:6]}"
        workspace = Workspace(
            name=data.workspace_name,
            slug=unique_slug,
            retention_days=30,
        )
        db.add(workspace)
        await db.flush()

        # Назначение роли OWNER
        membership = WorkspaceMember(
            workspace_id=workspace.id,
            user_id=user.id,
            role=WorkspaceRole.OWNER,
        )
        db.add(membership)
        await db.flush()

        # Запись в аудит-лог
        await AuditService.log_action(
            db=db,
            workspace_id=workspace.id,
            user_id=user.id,
            action=AuditAction.USER_REGISTERED,
            entity_type="User",
            entity_id=str(user.id),
            metadata={"email": user.email, "workspace_name": workspace.name},
            ip_address=ip_address,
        )
        await AuditService.log_action(
            db=db,
            workspace_id=workspace.id,
            user_id=user.id,
            action=AuditAction.WORKSPACE_CREATED,
            entity_type="Workspace",
            entity_id=str(workspace.id),
            metadata={"name": workspace.name, "slug": workspace.slug},
            ip_address=ip_address,
        )

        # Генерация токенов
        access_token = create_access_token(
            subject=str(user.id),
            extra_claims={"email": user.email},
        )
        refresh_token = create_refresh_token(subject=str(user.id))

        tokens = TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            expires_in=settings.JWT_ACCESS_EXPIRE_MINUTES * 60,
        )

        return user, workspace, tokens

    @staticmethod
    async def login(
        db: AsyncSession,
        data: LoginRequest,
        ip_address: str | None = None,
    ) -> tuple[User, TokenResponse]:
        """Аутентификация пользователя по email и паролю."""
        stmt = select(User).where(User.email == data.email.lower().strip())
        result = await db.execute(stmt)
        user = result.scalar_one_or_none()

        if not user or not verify_password(data.password, user.password_hash):
            raise PulseForgeException(
                code=ErrorCode.INVALID_CREDENTIALS,
                message="Неверный адрес электронной почты или пароль",
                status_code=401,
            )

        if not user.is_active:
            raise PulseForgeException(
                code=ErrorCode.FORBIDDEN,
                message="Учетная запись отключена",
                status_code=403,
            )

        user.last_login_at = datetime.now(timezone.utc)
        await db.flush()

        # Генерация токенов
        access_token = create_access_token(
            subject=str(user.id),
            extra_claims={"email": user.email},
        )
        refresh_token = create_refresh_token(subject=str(user.id))

        tokens = TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            expires_in=settings.JWT_ACCESS_EXPIRE_MINUTES * 60,
        )

        return user, tokens

    @staticmethod
    async def refresh_tokens(
        db: AsyncSession,
        refresh_token_str: str,
    ) -> TokenResponse:
        """Обновление токена доступа с помощью refresh-токена."""
        payload = decode_token(refresh_token_str, expected_type="refresh")
        user_id_str = payload.get("sub")
        if not user_id_str:
            raise PulseForgeException(
                code=ErrorCode.UNAUTHORIZED,
                message="Недействительный токен обновления",
                status_code=401,
            )

        user_id = uuid.UUID(user_id_str)
        stmt = select(User).where(User.id == user_id, User.is_active.is_(True))
        result = await db.execute(stmt)
        user = result.scalar_one_or_none()

        if not user:
            raise PulseForgeException(
                code=ErrorCode.USER_NOT_FOUND,
                message="Пользователь не найден",
                status_code=401,
            )

        new_access_token = create_access_token(
            subject=str(user.id),
            extra_claims={"email": user.email},
        )
        new_refresh_token = create_refresh_token(subject=str(user.id))

        return TokenResponse(
            access_token=new_access_token,
            refresh_token=new_refresh_token,
            token_type="bearer",
            expires_in=settings.JWT_ACCESS_EXPIRE_MINUTES * 60,
        )
