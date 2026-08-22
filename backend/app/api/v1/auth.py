from typing import Any
from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_client_ip, get_current_user
from app.core.rate_limit import check_rate_limit
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import (
    LoginRequest,
    RefreshTokenRequest,
    RegisterRequest,
    TokenResponse,
    UserProfile,
)
from app.schemas.common import MessageResponse
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Аутентификация"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(
    request: Request,
    data: RegisterRequest,
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Регистрация нового пользователя с созданием начального рабочего пространства."""
    ip = get_client_ip(request)
    await check_rate_limit(f"auth_register:{ip}", max_requests=10, window_seconds=60)
    user, workspace, tokens = await AuthService.register(db=db, data=data, ip_address=ip)
    return tokens


@router.post("/login", response_model=TokenResponse)
async def login(
    request: Request,
    data: LoginRequest,
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Вход пользователя в систему по email и паролю."""
    ip = get_client_ip(request)
    await check_rate_limit(f"auth_login:{ip}", max_requests=20, window_seconds=60)
    user, tokens = await AuthService.login(db=db, data=data, ip_address=ip)
    return tokens


@router.post("/refresh", response_model=TokenResponse)
async def refresh(
    data: RefreshTokenRequest,
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Обновление JWT Access токена по Refresh токену."""
    tokens = await AuthService.refresh_tokens(db=db, refresh_token_str=data.refresh_token)
    return tokens


@router.post("/logout", response_model=MessageResponse)
async def logout(
    current_user: User = Depends(get_current_user),
) -> Any:
    """Завершение пользовательской сессии."""
    return MessageResponse(message="Сессия успешно завершена")


@router.get("/me", response_model=UserProfile)
async def get_current_user_profile(
    current_user: User = Depends(get_current_user),
) -> Any:
    """Получение профиля текущего аутентифицированного пользователя."""
    return current_user
