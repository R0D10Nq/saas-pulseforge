import json
import pytest
from httpx import AsyncClient

from app.core.security import compute_hmac_sha256
from app.models.endpoint import Endpoint
from app.models.workspace import Workspace


@pytest.mark.asyncio
async def test_ingest_json_webhook(client: AsyncClient, test_endpoint: Endpoint):
    payload = {"event": "payment.succeeded", "amount": 1000, "currency": "RUB"}
    resp = await client.post(
        f"/api/v1/ingest/{test_endpoint.public_key}",
        json=payload,
    )
    assert resp.status_code == 202
    data = resp.json()
    assert data["status"] == "accepted"
    assert "event_id" in data


@pytest.mark.asyncio
async def test_ingest_invalid_json_is_preserved(client: AsyncClient, test_endpoint: Endpoint):
    raw_text = "INVALID_JSON_BODY=true&custom_data=123"
    resp = await client.post(
        f"/api/v1/ingest/{test_endpoint.public_key}",
        content=raw_text,
        headers={"Content-Type": "text/plain"},
    )
    assert resp.status_code == 202
    data = resp.json()
    assert data["status"] == "accepted"


@pytest.mark.asyncio
async def test_ingest_hmac_signature_validation(client: AsyncClient, test_endpoint: Endpoint):
    payload_bytes = b'{"action": "deploy.success"}'
    valid_sig = compute_hmac_sha256(test_endpoint.secret, payload_bytes)

    # 1. Valid signature
    resp1 = await client.post(
        f"/api/v1/ingest/{test_endpoint.public_key}",
        content=payload_bytes,
        headers={
            "Content-Type": "application/json",
            "X-PulseForge-Signature": valid_sig,
        },
    )
    assert resp1.status_code == 202

    # 2. Invalid signature
    resp2 = await client.post(
        f"/api/v1/ingest/{test_endpoint.public_key}",
        content=payload_bytes,
        headers={
            "Content-Type": "application/json",
            "X-PulseForge-Signature": "wrong_invalid_signature_hash",
        },
    )
    assert resp2.status_code == 401
    assert resp2.json()["error"]["code"] == "INVALID_SIGNATURE"


@pytest.mark.asyncio
async def test_ingest_idempotency_key(client: AsyncClient, test_endpoint: Endpoint):
    payload = {"transaction_id": "tx_9999"}
    idempotency_key = "idemp_unique_key_001"

    # First request
    resp1 = await client.post(
        f"/api/v1/ingest/{test_endpoint.public_key}",
        json=payload,
        headers={"X-Event-ID": idempotency_key},
    )
    assert resp1.status_code == 202
    event_id1 = resp1.json()["event_id"]

    # Duplicate request with same key
    resp2 = await client.post(
        f"/api/v1/ingest/{test_endpoint.public_key}",
        json=payload,
        headers={"X-Event-ID": idempotency_key},
    )
    assert resp2.status_code == 202
    event_id2 = resp2.json()["event_id"]

    # Must return the SAME event_id
    assert event_id1 == event_id2


@pytest.mark.asyncio
async def test_ingest_payload_too_large(client: AsyncClient, test_endpoint: Endpoint):
    huge_body = b"A" * (1048576 + 50)  # > 1 MB
    resp = await client.post(
        f"/api/v1/ingest/{test_endpoint.public_key}",
        content=huge_body,
        headers={"Content-Type": "application/octet-stream"},
    )
    assert resp.status_code == 413
    assert resp.json()["error"]["code"] == "PAYLOAD_TOO_LARGE"
