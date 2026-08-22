import uuid
import pytest
import httpx
from unittest.mock import AsyncMock, patch
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.delivery import DeliveryStatus
from app.models.event import EventStatus
from app.services.delivery_service import DeliveryService


@pytest.mark.asyncio
async def test_full_e2e_user_journey(client: AsyncClient, db_session: AsyncSession):
    # 1. Register
    reg_payload = {
        "email": "alex@forge.com",
        "password": "ForgePassword2026!",
        "first_name": "Алексей",
        "last_name": "Смирнов",
        "workspace_name": "PulseForge Продакшн",
    }
    reg_resp = await client.post("/api/v1/auth/register", json=reg_payload)
    assert reg_resp.status_code == 201
    auth_data = reg_resp.json()
    token = auth_data["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 2. Get workspaces
    ws_resp = await client.get("/api/v1/workspaces", headers=headers)
    assert ws_resp.status_code == 200
    workspaces = ws_resp.json()
    assert len(workspaces) >= 1
    workspace_id = workspaces[0]["id"]

    # 3. Create Project
    prj_resp = await client.post(
        f"/api/v1/workspaces/{workspace_id}/projects",
        headers=headers,
        json={"name": "Billing Services", "description": "Счета и платежи"},
    )
    assert prj_resp.status_code == 201
    project_id = prj_resp.json()["id"]

    # 4. Create Endpoint
    ep_resp = await client.post(
        f"/api/v1/workspaces/{workspace_id}/projects/{project_id}/endpoints",
        headers=headers,
        json={
            "name": "Stripe Live Webhook",
            "target_url": "http://mock-target:8080/webhook",
            "timeout_seconds": 10,
            "max_retries": 2,
            "retry_backoff_seconds": 1,
        },
    )
    assert ep_resp.status_code == 201
    endpoint = ep_resp.json()
    public_key = endpoint["public_key"]

    # 5. Ingest Webhook (POST /ingest/{public_key})
    event_payload = {"type": "invoice.paid", "amount": 15000, "customer": "cust_12345"}
    ingest_resp = await client.post(
        f"/api/v1/ingest/{public_key}",
        json=event_payload,
        headers={"X-Event-ID": "e2e_evt_001"},
    )
    assert ingest_resp.status_code == 202
    event_id = uuid.UUID(ingest_resp.json()["event_id"])

    # 6. Execute Delivery (mocking target 200)
    mock_resp_200 = httpx.Response(
        status_code=200,
        headers={"Content-Type": "application/json"},
        text='{"status": "delivered_successfully"}',
        request=httpx.Request("POST", "http://mock-target:8080/webhook"),
    )
    with patch("httpx.AsyncClient.request", new_callable=AsyncMock) as mock_req:
        mock_req.return_value = mock_resp_200
        deliv, should_retry = await DeliveryService.execute_delivery(
            db=db_session,
            event_id=event_id,
        )
        assert deliv.status == DeliveryStatus.SUCCESS
        assert should_retry is False

    # 7. Check Event Detail via API
    detail_resp = await client.get(
        f"/api/v1/workspaces/{workspace_id}/events/{event_id}",
        headers=headers,
    )
    assert detail_resp.status_code == 200
    ev_detail = detail_resp.json()
    assert ev_detail["event_type"] == "invoice.paid"
    assert ev_detail["status"] == "DELIVERED"
    assert len(ev_detail["deliveries"]) == 1
    assert ev_detail["deliveries"][0]["response_status"] == 200

    # 8. Replay Event
    replay_resp = await client.post(
        f"/api/v1/workspaces/{workspace_id}/events/{event_id}/replay",
        headers=headers,
    )
    assert replay_resp.status_code == 202
    replay_deliv = replay_resp.json()
    assert replay_deliv["attempt_number"] == 2
    assert replay_deliv["is_manual_replay"] is True

    # 9. Execute Replay Delivery with 500 error
    mock_resp_500 = httpx.Response(
        status_code=500,
        headers={"Content-Type": "application/json"},
        text='{"error": "Target service unavailable"}',
        request=httpx.Request("POST", "http://mock-target:8080/webhook"),
    )
    with patch("httpx.AsyncClient.request", new_callable=AsyncMock) as mock_req:
        mock_req.return_value = mock_resp_500
        deliv2, should_retry2 = await DeliveryService.execute_delivery(
            db=db_session,
            event_id=event_id,
            delivery_id=uuid.UUID(replay_deliv["id"]),
        )
        assert deliv2.status == DeliveryStatus.FAILED
        assert should_retry2 is True  # 500 triggers retry

    # 10. Verify Analytics Dashboard
    analytics_resp = await client.get(
        f"/api/v1/workspaces/{workspace_id}/analytics/overview?days=7",
        headers=headers,
    )
    assert analytics_resp.status_code == 200
    analytics = analytics_resp.json()
    assert analytics["summary"]["total_events"] >= 1
    assert len(analytics["endpoint_health"]) >= 1
