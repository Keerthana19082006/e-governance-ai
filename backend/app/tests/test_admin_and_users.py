import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_admin_stats_access(client: AsyncClient, admin_auth_headers: dict):
    response = await client.get("/api/admin/stats", headers=admin_auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert "totalUsers" in data
    assert "totalServices" in data
    assert "totalDocuments" in data
    assert "totalCenters" in data
    assert "queriesByMonth" in data
    assert "servicesByCategory" in data
    assert "centersByType" in data


@pytest.mark.asyncio
async def test_citizen_cannot_access_admin_stats(client: AsyncClient, citizen_auth_headers: dict):
    response = await client.get("/api/admin/stats", headers=citizen_auth_headers)
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_admin_logs(client: AsyncClient, admin_auth_headers: dict):
    response = await client.get("/api/admin/logs", headers=admin_auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)


@pytest.mark.asyncio
async def test_user_profile_update(client: AsyncClient, citizen_auth_headers: dict):
    update_res = await client.put(
        "/api/users/me",
        json={"phone": "+91 91234 56789", "state": "Kerala"},
        headers=citizen_auth_headers,
    )
    assert update_res.status_code == 200
    assert update_res.json()["phone"] == "+91 91234 56789"
    assert update_res.json()["state"] == "Kerala"


@pytest.mark.asyncio
async def test_user_saved_services(client: AsyncClient, citizen_auth_headers: dict):
    # Save service
    post_res = await client.post(
        "/api/users/saved-services/test-pan-card",
        headers=citizen_auth_headers,
    )
    assert post_res.status_code == 200
    assert "test-pan-card" in post_res.json()["savedServiceIds"]

    # Get saved
    get_res = await client.get("/api/users/saved-services", headers=citizen_auth_headers)
    assert get_res.status_code == 200
    assert "test-pan-card" in get_res.json()["savedServiceIds"]

    # Delete saved
    del_res = await client.delete(
        "/api/users/saved-services/test-pan-card",
        headers=citizen_auth_headers,
    )
    assert del_res.status_code == 200
    assert "test-pan-card" not in del_res.json()["savedServiceIds"]
