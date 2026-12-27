import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_list_documents(client: AsyncClient):
    response = await client.get("/api/documents")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 1
    assert data[0]["id"] == "test-doc-aadhaar"


@pytest.mark.asyncio
async def test_get_document_by_id(client: AsyncClient):
    response = await client.get("/api/documents/test-doc-aadhaar")
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Aadhaar Card"
    assert "Original PVC Card" in data["acceptableProofs"]


@pytest.mark.asyncio
async def test_get_document_not_found(client: AsyncClient):
    response = await client.get("/api/documents/non-existent-doc")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_admin_create_document(client: AsyncClient, admin_auth_headers: dict):
    payload = {
        "name": "Voter ID Card",
        "category": "identity",
        "description": "Electors Photo Identity Card",
        "acceptableProofs": ["EPIC PVC Card", "e-EPIC"],
        "instructions": "Must show correct AC name",
        "services": ["Passport"],
    }
    response = await client.post("/api/documents", json=payload, headers=admin_auth_headers)
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Voter ID Card"


@pytest.mark.asyncio
async def test_citizen_cannot_create_document(client: AsyncClient, citizen_auth_headers: dict):
    payload = {
        "name": "Fake Document",
        "category": "identity",
        "description": "Fake",
        "acceptableProofs": [],
        "instructions": "",
        "services": [],
    }
    response = await client.post("/api/documents", json=payload, headers=citizen_auth_headers)
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_admin_update_and_delete_document(client: AsyncClient, admin_auth_headers: dict):
    # Update
    up_res = await client.put(
        "/api/documents/test-doc-aadhaar",
        json={"instructions": "Updated instruction test."},
        headers=admin_auth_headers,
    )
    assert up_res.status_code == 200
    assert up_res.json()["instructions"] == "Updated instruction test."

    # Delete
    del_res = await client.delete("/api/documents/test-doc-aadhaar", headers=admin_auth_headers)
    assert del_res.status_code == 200
    assert del_res.json()["status"] == "success"
