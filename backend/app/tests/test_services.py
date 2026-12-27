import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_list_services(client: AsyncClient):
    response = await client.get("/api/services")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 1
    assert data[0]["code"] == "TEST-PAN-01"


@pytest.mark.asyncio
async def test_search_services(client: AsyncClient):
    response = await client.get("/api/services/search?q=pan")
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 1
    assert "PAN" in data[0]["title"]


@pytest.mark.asyncio
async def test_get_categories(client: AsyncClient):
    response = await client.get("/api/services/categories")
    assert response.status_code == 200
    data = response.json()
    assert "identity" in data


@pytest.mark.asyncio
async def test_get_service_by_id(client: AsyncClient):
    response = await client.get("/api/services/test-pan-card")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == "test-pan-card"
    assert len(data["steps"]) == 2
    assert len(data["faqs"]) == 1


@pytest.mark.asyncio
async def test_get_service_not_found(client: AsyncClient):
    response = await client.get("/api/services/non-existent-service-id")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_get_service_guidance(client: AsyncClient):
    response = await client.get("/api/services/test-pan-card/guidance")
    assert response.status_code == 200
    data = response.json()
    assert "eligibility" in data
    assert "steps" in data
    assert "disclaimer" in data
    assert data["officialPortalUrl"] == "https://onlineservices.nsdl.com"


@pytest.mark.asyncio
async def test_admin_create_service_success(client: AsyncClient, admin_auth_headers: dict):
    payload = {
        "title": "New Passport Application",
        "code": "TEST-PASS-02",
        "category": "identity",
        "shortDescription": "Apply for Indian Passport",
        "fullDescription": "Passport application processed by Ministry of External Affairs",
        "eligibility": ["Citizen of India"],
        "requiredDocuments": ["Aadhaar", "Birth Certificate"],
        "processingTime": "15 days",
        "fee": "₹1500",
        "officialPortalUrl": "https://passportindia.gov.in",
        "officialPortalName": "Passport Seva",
        "iconName": "Globe",
        "isPopular": True,
        "steps": [
            {"stepNumber": 1, "title": "Online Form", "description": "Fill details"},
        ],
        "faqs": [
            {"question": "How to track?", "answer": "Use ARN number"},
        ],
    }
    response = await client.post("/api/services", json=payload, headers=admin_auth_headers)
    assert response.status_code == 201
    data = response.json()
    assert data["code"] == "TEST-PASS-02"
    assert data["title"] == "New Passport Application"


@pytest.mark.asyncio
async def test_citizen_cannot_create_service(client: AsyncClient, citizen_auth_headers: dict):
    payload = {
        "title": "Unauthorized Service",
        "code": "TEST-UNAUTH-01",
        "category": "identity",
        "shortDescription": "Test",
        "fullDescription": "Test",
        "processingTime": "1 day",
        "fee": "Free",
        "officialPortalUrl": "https://test.gov.in",
        "officialPortalName": "Test",
    }
    response = await client.post("/api/services", json=payload, headers=citizen_auth_headers)
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_admin_update_and_delete_service(client: AsyncClient, admin_auth_headers: dict):
    # Update
    update_res = await client.put(
        "/api/services/test-pan-card",
        json={"fee": "₹200", "isPopular": False},
        headers=admin_auth_headers,
    )
    assert update_res.status_code == 200
    assert update_res.json()["fee"] == "₹200"

    # Delete
    del_res = await client.delete("/api/services/test-pan-card", headers=admin_auth_headers)
    assert del_res.status_code == 200
    assert del_res.json()["status"] == "success"

    # Confirm 404
    get_res = await client.get("/api/services/test-pan-card")
    assert get_res.status_code == 404
