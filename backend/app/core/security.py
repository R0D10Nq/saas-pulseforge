import hmac
import hashlib
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional, Tuple
import bcrypt
import jwt

from app.core.config import settings
from app.core.errors import ErrorCode, PulseForgeException


def hash_password(password: str) -> str:
    """Хеширование пароля с помощью bcrypt."""
    pwd_bytes = password.encode("utf-8")[:72]
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(pwd_bytes, salt).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Проверка соответствия пароля хешу."""
    pwd_bytes = plain_password.encode("utf-8")[:72]
    hash_bytes = hashed_password.encode("utf-8")
    try:
        return bcrypt.checkpw(pwd_bytes, hash_bytes)
    except Exception:
        return False


def create_access_token(
    subject: str,
    extra_claims: Optional[Dict[str, Any]] = None,
    expires_delta: Optional[timedelta] = None,
) -> str:
    """Создание JWT Access токена."""
    now = datetime.now(timezone.utc)
    if expires_delta:
        expire = now + expires_delta
    else:
        expire = now + timedelta(minutes=settings.JWT_ACCESS_EXPIRE_MINUTES)

    to_encode = {
        "sub": str(subject),
        "type": "access",
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
        "jti": str(uuid.uuid4()),
    }
    if extra_claims:
        to_encode.update(extra_claims)

    encoded_jwt = jwt.encode(
        to_encode,
        settings.JWT_SECRET,
        algorithm=settings.JWT_ALGORITHM,
    )
    return encoded_jwt


def create_refresh_token(
    subject: str,
    expires_delta: Optional[timedelta] = None,
) -> str:
    """Создание JWT Refresh токена."""
    now = datetime.now(timezone.utc)
    if expires_delta:
        expire = now + expires_delta
    else:
        expire = now + timedelta(days=settings.JWT_REFRESH_EXPIRE_DAYS)

    to_encode = {
        "sub": str(subject),
        "type": "refresh",
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
        "jti": str(uuid.uuid4()),
    }

    encoded_jwt = jwt.encode(
        to_encode,
        settings.JWT_SECRET,
        algorithm=settings.JWT_ALGORITHM,
    )
    return encoded_jwt


def decode_token(token: str, expected_type: str = "access") -> Dict[str, Any]:
    """Декодирование и валидация JWT токена."""
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET,
            algorithms=[settings.JWT_ALGORITHM],
        )
        token_type = payload.get("type")
        if token_type != expected_type:
            raise PulseForgeException(
                code=ErrorCode.UNAUTHORIZED,
                message=f"Неверный тип токена, ожидался {expected_type}",
                status_code=401,
            )
        return payload
    except jwt.ExpiredSignatureError:
        raise PulseForgeException(
            code=ErrorCode.UNAUTHORIZED,
            message="Срок действия токена истек",
            status_code=401,
        )
    except jwt.PyJWTError:
        raise PulseForgeException(
            code=ErrorCode.UNAUTHORIZED,
            message="Недействительный токен авторизации",
            status_code=401,
        )


def compute_hmac_sha256(secret: str, raw_payload: bytes) -> str:
    """
    Вычисление подписи HMAC SHA-256 по сырым байтам запроса.
    """
    key = secret.encode("utf-8")
    signature = hmac.new(key, raw_payload, hashlib.sha256).hexdigest()
    return signature


def verify_hmac_sha256(secret: str, raw_payload: bytes, signature: str) -> bool:
    """
    Безопасная проверка HMAC подписи (защита от timing attacks).
    """
    expected = compute_hmac_sha256(secret, raw_payload)
    return hmac.compare_digest(expected, signature)


def generate_endpoint_credentials() -> Tuple[str, str]:
    """
    Генерация уникального public_key и secret для вебхук-эндпоинта.
    """
    public_key = f"pk_{uuid.uuid4().hex[:20]}"
    secret = f"whsec_{uuid.uuid4().hex}"
    return public_key, secret
