import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_list_centers(client: AsyncClient):
    response = await client.get("/api/centers")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 1
    assert data[0]["id"] == "test-cnt-1"


@pytest.mark.asyncio
async def test_filter_centers_by_city(client: AsyncClient):
    response = await client.get("/api/centers?city=Chennai")
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 1
    assert data[0]["city"] == "Chennai"


@pytest.mark.asyncio
async def test_nearby_centers_search(client: AsyncClient):
    # Search around Chennai coordinates (lat 13.08, lng 80.27)
    response = await client.get("/api/centers/nearby?latitude=13.08&longitude=80.27&radius=10")
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 1
    assert data[0]["distanceKm"] is not None
    assert data[0]["distanceKm"] <= 10.0


@pytest.mark.asyncio
async def test_get_center_by_id(client: AsyncClient):
    response = await client.get("/api/centers/test-cnt-1")
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Chennai Central Aadhaar Kendra"


@pytest.mark.asyncio
async def test_get_center_not_found(client: AsyncClient):
    response = await client.get("/api/centers/non-existent-center")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_admin_create_center(client: AsyncClient, admin_auth_headers: dict):
    payload = {
        "name": "e-Sevai Center T. Nagar",
        "type": "eseva",
        "address": "45 Usman Road",
        "city": "Chennai",
        "state": "Tamil Nadu",
        "pincode": "600017",
        "lat": 13.0418,
        "lng": 80.2341,
        "phone": "+91 44 2434 0000",
        "openingHours": "10:00 AM - 05:00 PM",
        "workingDays": "Monday to Friday",
        "servicesOffered": ["Income Certificate", "Community Certificate"],
    }
    response = await client.post("/api/centers", json=payload, headers=admin_auth_headers)
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "e-Sevai Center T. Nagar"


@pytest.mark.asyncio
async def test_citizen_cannot_create_center(client: AsyncClient, citizen_auth_headers: dict):
    payload = {
        "name": "Unauthorized Center",
        "type": "csc",
        "address": "Street",
        "city": "City",
        "state": "State",
        "pincode": "000000",
        "lat": 10.0,
        "lng": 10.0,
        "phone": "00000",
        "openingHours": "9-5",
        "workingDays": "Mon-Fri",
    }
    response = await client.post("/api/centers", json=payload, headers=citizen_auth_headers)
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_admin_delete_center(client: AsyncClient, admin_auth_headers: dict):
    del_res = await client.delete("/api/centers/test-cnt-1", headers=admin_auth_headers)
    assert del_res.status_code == 200
    assert del_res.json()["status"] == "success"
