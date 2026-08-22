import pytest
from httpx import AsyncClient
from app.models.project import Project
from app.models.workspace import Workspace


@pytest.mark.asyncio
async def test_project_and_endpoint_lifecycle(
    client: AsyncClient,
    auth_headers: dict,
    test_workspace: Workspace,
):
    # 1. Create project
    prj_resp = await client.post(
        f"/api/v1/workspaces/{test_workspace.id}/projects",
        headers=auth_headers,
        json={
            "name": "Интеграции CRM",
            "description": "Эндпоинты для CRM",
        },
    )
    assert prj_resp.status_code == 201
    prj = prj_resp.json()
    project_id = prj["id"]
    assert prj["name"] == "Интеграции CRM"

    # 2. Create endpoint
    ep_resp = await client.post(
        f"/api/v1/workspaces/{test_workspace.id}/projects/{project_id}/endpoints",
        headers=auth_headers,
        json={
            "name": "AmoCRM Webhook",
            "target_url": "http://mock-target:8080/webhook",
            "timeout_seconds": 15,
            "max_retries": 3,
            "retry_backoff_seconds": 2,
        },
    )
    assert ep_resp.status_code == 201
    ep_data = ep_resp.json()
    endpoint_id = ep_data["id"]
    assert ep_data["name"] == "AmoCRM Webhook"
    assert "public_key" in ep_data
    assert "secret" in ep_data  # Secret returned ON CREATION

    # 3. List endpoints (verify secret is NOT in public list schema)
    list_ep_resp = await client.get(
        f"/api/v1/workspaces/{test_workspace.id}/projects/{project_id}/endpoints",
        headers=auth_headers,
    )
    assert list_ep_resp.status_code == 200
    ep_list = list_ep_resp.json()
    assert len(ep_list) == 1
    assert "secret" not in ep_list[0]  # Secret must NOT be exposed

    # 4. Update endpoint
    up_ep_resp = await client.put(
        f"/api/v1/workspaces/{test_workspace.id}/projects/{project_id}/endpoints/{endpoint_id}",
        headers=auth_headers,
        json={"name": "AmoCRM Webhook Updated", "is_active": False},
    )
    assert up_ep_resp.status_code == 200
    assert up_ep_resp.json()["name"] == "AmoCRM Webhook Updated"
    assert up_ep_resp.json()["is_active"] is False

    # 5. Delete endpoint
    del_ep_resp = await client.delete(
        f"/api/v1/workspaces/{test_workspace.id}/projects/{project_id}/endpoints/{endpoint_id}",
        headers=auth_headers,
    )
    assert del_ep_resp.status_code == 200
