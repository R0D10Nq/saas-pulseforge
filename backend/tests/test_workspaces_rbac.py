import pytest
import uuid
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token, hash_password
from app.models.user import User
from app.models.workspace import Workspace, WorkspaceMember, WorkspaceRole


@pytest.mark.asyncio
async def test_workspace_crud(client: AsyncClient, auth_headers: dict, test_workspace: Workspace):
    # 1. List
    resp = await client.get("/api/v1/workspaces", headers=auth_headers)
    assert resp.status_code == 200
    workspaces = resp.json()
    assert len(workspaces) >= 1
    assert any(ws["id"] == str(test_workspace.id) for ws in workspaces)

    # 2. Create another workspace
    create_resp = await client.post(
        "/api/v1/workspaces",
        headers=auth_headers,
        json={"name": "Второй воркспейс", "slug": "second-workspace"},
    )
    assert create_resp.status_code == 201
    second_ws = create_resp.json()
    assert second_ws["name"] == "Второй воркспейс"

    # 3. Update
    update_resp = await client.put(
        f"/api/v1/workspaces/{second_ws['id']}",
        headers=auth_headers,
        json={"name": "Обновленный воркспейс", "retention_days": 60},
    )
    assert update_resp.status_code == 200
    assert update_resp.json()["name"] == "Обновленный воркспейс"

    # 4. Delete
    del_resp = await client.delete(
        f"/api/v1/workspaces/{second_ws['id']}",
        headers=auth_headers,
    )
    assert del_resp.status_code == 200


@pytest.mark.asyncio
async def test_members_and_last_owner_protection(
    client: AsyncClient,
    db_session: AsyncSession,
    auth_headers: dict,
    test_user: User,
    test_workspace: Workspace,
):
    # 1. List members
    resp = await client.get(
        f"/api/v1/workspaces/{test_workspace.id}/members",
        headers=auth_headers,
    )
    assert resp.status_code == 200
    members = resp.json()
    assert len(members) == 1
    assert members[0]["role"] == "OWNER"

    # 2. Invite a new member
    invite_resp = await client.post(
        f"/api/v1/workspaces/{test_workspace.id}/members",
        headers=auth_headers,
        json={"email": "colleague@test.com", "role": "MEMBER"},
    )
    assert invite_resp.status_code == 201
    new_member = invite_resp.json()
    assert new_member["role"] == "MEMBER"

    # 3. Attempt to demote the ONLY owner (should fail)
    demote_resp = await client.put(
        f"/api/v1/workspaces/{test_workspace.id}/members/{test_user.id}",
        headers=auth_headers,
        json={"role": "VIEWER"},
    )
    assert demote_resp.status_code == 400
    assert demote_resp.json()["error"]["code"] == "LAST_OWNER_CANNOT_BE_REMOVED"

    # 4. Attempt to remove the ONLY owner (should fail)
    remove_resp = await client.delete(
        f"/api/v1/workspaces/{test_workspace.id}/members/{test_user.id}",
        headers=auth_headers,
    )
    assert remove_resp.status_code == 400
    assert remove_resp.json()["error"]["code"] == "LAST_OWNER_CANNOT_BE_REMOVED"


@pytest.mark.asyncio
async def test_rbac_viewer_restrictions(
    client: AsyncClient,
    db_session: AsyncSession,
    test_workspace: Workspace,
):
    # Create a viewer user
    viewer_user = User(
        email="viewer@test.com",
        password_hash=hash_password("Pass123!"),
        first_name="Зритель",
        is_active=True,
    )
    db_session.add(viewer_user)
    await db_session.flush()

    member = WorkspaceMember(
        workspace_id=test_workspace.id,
        user_id=viewer_user.id,
        role=WorkspaceRole.VIEWER,
    )
    db_session.add(member)
    await db_session.flush()

    viewer_token = create_access_token(str(viewer_user.id), {"email": viewer_user.email})
    viewer_headers = {"Authorization": f"Bearer {viewer_token}"}

    # Viewer CAN view workspace projects
    get_resp = await client.get(
        f"/api/v1/workspaces/{test_workspace.id}/projects",
        headers=viewer_headers,
    )
    assert get_resp.status_code == 200

    # Viewer CANNOT create projects
    post_resp = await client.post(
        f"/api/v1/workspaces/{test_workspace.id}/projects",
        headers=viewer_headers,
        json={"name": "Запрещенный проект"},
    )
    assert post_resp.status_code == 403
    assert post_resp.json()["error"]["code"] == "FORBIDDEN"

    # Viewer CANNOT delete workspace
    del_resp = await client.delete(
        f"/api/v1/workspaces/{test_workspace.id}",
        headers=viewer_headers,
    )
    assert del_resp.status_code == 403
    assert del_resp.json()["error"]["code"] == "FORBIDDEN"
