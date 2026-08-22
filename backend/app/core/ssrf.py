import ipaddress
import socket
from urllib.parse import urlparse

from app.core.config import settings
from app.core.errors import ErrorCode, PulseForgeException


def is_ip_private(ip_str: str) -> bool:
    """Проверка, является ли IP-адрес приватным, локальным или зарезервированным."""
    try:
        ip = ipaddress.ip_address(ip_str)
        return (
            ip.is_private
            or ip.is_loopback
            or ip.is_link_local
            or ip.is_multicast
            or ip.is_reserved
            or ip.is_unspecified
        )
    except ValueError:
        return True


def validate_target_url(url: str, allow_private: bool | None = None) -> str:
    """
    Валидация целевого URL на предмет защиты от SSRF.
    Блокирует localhost, частные IP подсети и недопустимые схемы.
    """
    if allow_private is None:
        allow_private = settings.ALLOW_PRIVATE_IPS_FOR_TESTS

    if not url or not isinstance(url, str):
        raise PulseForgeException(
            code=ErrorCode.INVALID_TARGET_URL,
            message="Целевой URL не может быть пустым",
            status_code=422,
        )

    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        raise PulseForgeException(
            code=ErrorCode.INVALID_TARGET_URL,
            message="Разрешены только протоколы http и https",
            status_code=422,
        )

    hostname = parsed.hostname
    if not hostname:
        raise PulseForgeException(
            code=ErrorCode.INVALID_TARGET_URL,
            message="В целевом URL отсутствует хост",
            status_code=422,
        )

    # Если разрешены приватные IP для тестов / разработки
    if allow_private:
        return url

    # Блокировка очевидных локальных хостов
    if hostname.lower() in ("localhost", "127.0.0.1", "::1", "0.0.0.0", "mock-target"):
        raise PulseForgeException(
            code=ErrorCode.INVALID_TARGET_URL,
            message="Запросы на локальные и внутренние адреса запрещены (SSRF)",
            status_code=422,
        )

    # Проверка, если передан прямой IP
    try:
        ip = ipaddress.ip_address(hostname)
        if is_ip_private(str(ip)):
            raise PulseForgeException(
                code=ErrorCode.INVALID_TARGET_URL,
                message="Запросы на приватные и зарезервированные IP-адреса запрещены",
                status_code=422,
            )
        return url
    except ValueError:
        # Это доменное имя, резолвим DNS
        pass

    try:
        addr_info = socket.getaddrinfo(hostname, None)
        for entry in addr_info:
            ip_str = entry[4][0]
            if is_ip_private(ip_str):
                raise PulseForgeException(
                    code=ErrorCode.INVALID_TARGET_URL,
                    message=f"Домен резолвится в приватный IP адрес {ip_str} (SSRF защита)",
                    status_code=422,
                )
    except socket.gaierror:
        # Если DNS временно недоступен локально, разрешаем доменное имя если оно валидно
        pass

    return url
