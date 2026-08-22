from datetime import datetime, timedelta, timezone
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.delivery import Delivery, DeliveryStatus
from app.models.endpoint import Endpoint
from app.models.event import Event, EventStatus
from app.models.workspace import Workspace
from app.services.endpoint_service import EndpointService


def test_endpoint_health_calculation():
    # 0 events -> Healthy
    assert EndpointService.calculate_health_status(0, 100.0) == "Healthy"
    # >= 99% -> Healthy
    assert EndpointService.calculate_health_status(100, 99.5) == "Healthy"
    # 95% <= rate < 99% -> Degraded
    assert EndpointService.calculate_health_status(100, 96.0) == "Degraded"
    # < 95% -> Down
    assert EndpointService.calculate_health_status(100, 91.0) == "Down"


@pytest.mark.asyncio
async def test_analytics_overview_endpoint(
    client: AsyncClient,
    db_session: AsyncSession,
    auth_headers: dict,
    test_workspace: Workspace,
    test_endpoint: Endpoint,
):
    now = datetime.now(timezone.utc)

    # 1. Create a successful event + delivery
    ev1 = Event(
        endpoint_id=test_endpoint.id,
        event_type="test.success",
        received_at=now,
        status=EventStatus.DELIVERED,
    )
    db_session.add(ev1)
    await db_session.flush()

    d1 = Delivery(
        event_id=ev1.id,
        attempt_number=1,
        status=DeliveryStatus.SUCCESS,
        started_at=now,
        finished_at=now + timedelta(milliseconds=80),
        duration_ms=80,
        response_status=200,
    )
    db_session.add(d1)
    await db_session.flush()

    # 2. Query Analytics API
    resp = await client.get(
        f"/api/v1/workspaces/{test_workspace.id}/analytics/overview?days=7",
        headers=auth_headers,
    )
    assert resp.status_code == 200
    data = resp.json()

    assert "summary" in data
    assert data["summary"]["total_events"] >= 1
    assert data["summary"]["successful_deliveries"] >= 1
    assert data["summary"]["success_rate"] == 100.0
    assert "daily_chart" in data
    assert "endpoint_health" in data
