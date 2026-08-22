import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token, hash_password
from app.models.delivery import Delivery, DeliveryStatus
from app.models.endpoint import Endpoint
from app.models.event import Event, EventStatus
from app.models.user import User
from app.models.workspace import Workspace, WorkspaceMember, WorkspaceRole


@pytest.mark.asyncio
async def test_replay_event_success(
    client: AsyncClient,
    db_session: AsyncSession,
    auth_headers: dict,
    test_workspace: Workspace,
    test_endpoint: Endpoint,
):
    # 1. Create an existing event with 1 delivery
    event = Event(
        endpoint_id=test_endpoint.id,
        event_type="order.paid",
        request_method="POST",
        content_type="application/json",
        headers={"Content-Type": "application/json"},
        payload={"order_id": 101},
        status=EventStatus.FAILED,
    )
    db_session.add(event)
    await db_session.flush()

    d1 = Delivery(
        event_id=event.id,
        attempt_number=1,
        status=DeliveryStatus.FAILED,
        response_status=500,
    )
    db_session.add(d1)
    await db_session.flush()

    # 2. Trigger Replay
    resp = await client.post(
        f"/api/v1/workspaces/{test_workspace.id}/events/{event.id}/replay",
        headers=auth_headers,
    )
    assert resp.status_code == 202
    data = resp.json()
    assert data["attempt_number"] == 2
    assert data["is_manual_replay"] is True


@pytest.mark.asyncio
async def test_replay_event_viewer_forbidden(
    client: AsyncClient,
    db_session: AsyncSession,
    test_workspace: Workspace,
    test_endpoint: Endpoint,
):
    event = Event(
        endpoint_id=test_endpoint.id,
        event_type="order.paid",
        request_method="POST",
        content_type="application/json",
        headers={},
        payload={},
        status=EventStatus.DELIVERED,
    )
    db_session.add(event)
    await db_session.flush()

    # Create viewer
    viewer = User(
        email="viewer2@test.local",
        password_hash=hash_password("Pass123!"),
        first_name="Зритель 2",
        is_active=True,
    )
    db_session.add(viewer)
    await db_session.flush()

    db_session.add(
        WorkspaceMember(
            workspace_id=test_workspace.id,
            user_id=viewer.id,
            role=WorkspaceRole.VIEWER,
        )
    )
    await db_session.flush()

    token = create_access_token(str(viewer.id), {"email": viewer.email})
    headers = {"Authorization": f"Bearer {token}"}

    resp = await client.post(
        f"/api/v1/workspaces/{test_workspace.id}/events/{event.id}/replay",
        headers=headers,
    )
    assert resp.status_code == 403
    assert resp.json()["error"]["code"] == "FORBIDDEN"
