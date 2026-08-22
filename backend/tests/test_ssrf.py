import pytest
from app.core.errors import PulseForgeException
from app.core.ssrf import is_ip_private, validate_target_url


def test_ip_private_check():
    assert is_ip_private("127.0.0.1") is True
    assert is_ip_private("10.0.0.1") is True
    assert is_ip_private("172.16.0.5") is True
    assert is_ip_private("192.168.1.1") is True
    assert is_ip_private("169.254.1.1") is True
    assert is_ip_private("::1") is True
    assert is_ip_private("8.8.8.8") is False
    assert is_ip_private("1.1.1.1") is False


def test_validate_target_url_ssrf_protection():
    # 1. Valid public HTTP/HTTPS URLs
    assert validate_target_url("https://api.example.com/webhook", allow_private=False) == "https://api.example.com/webhook"
    assert validate_target_url("http://example.org/events", allow_private=False) == "http://example.org/events"

    # 2. Block localhost
    with pytest.raises(PulseForgeException) as exc:
        validate_target_url("http://localhost:8000/webhook", allow_private=False)
    assert exc.value.code == "INVALID_TARGET_URL"

    # 3. Block 127.0.0.1
    with pytest.raises(PulseForgeException) as exc:
        validate_target_url("http://127.0.0.1:8080/test", allow_private=False)
    assert exc.value.code == "INVALID_TARGET_URL"

    # 4. Block private IPv4 (192.168.0.1)
    with pytest.raises(PulseForgeException) as exc:
        validate_target_url("http://192.168.1.50/hook", allow_private=False)
    assert exc.value.code == "INVALID_TARGET_URL"

    # 5. Block invalid schemes
    with pytest.raises(PulseForgeException) as exc:
        validate_target_url("ftp://example.com/hook", allow_private=False)
    assert exc.value.code == "INVALID_TARGET_URL"

    with pytest.raises(PulseForgeException) as exc:
        validate_target_url("file:///etc/passwd", allow_private=False)
    assert exc.value.code == "INVALID_TARGET_URL"

    # 6. allow_private=True permits for dev/testing
    assert validate_target_url("http://localhost:8080/webhook", allow_private=True) == "http://localhost:8080/webhook"
