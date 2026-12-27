import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.user import User
from app.core.security import get_password_hash


@pytest.mark.asyncio
async def test_chat_conversation_idor_between_authenticated_users(
    client: AsyncClient, db_session: AsyncSession, citizen_auth_headers: dict, admin_auth_headers: dict
):
    # Citizen 1 starts a conversation
    res1 = await client.post(
        "/api/chatbot/message",
        json={"message": "How do I apply for PAN Card?", "language": "en"},
        headers=citizen_auth_headers,
    )
    assert res1.status_code == 200
    conv_id = res1.json()["conversationId"]

    # Other authenticated user cannot read, append to, or delete Citizen 1's conversation
    read_other = await client.get(
        f"/api/chatbot/conversations/{conv_id}",
        headers=admin_auth_headers,
    )
    assert read_other.status_code == 403

    append_other = await client.post(
        "/api/chatbot/message",
        json={"message": "Injected prompt", "language": "en", "conversationId": conv_id},
        headers=admin_auth_headers,
    )
    assert append_other.status_code == 403

    del_other = await client.delete(
        f"/api/chatbot/conversations/{conv_id}",
        headers=admin_auth_headers,
    )
    assert del_other.status_code == 403

    # Anonymous user also rejected
    anon_read = await client.get(f"/api/chatbot/conversations/{conv_id}")
    assert anon_read.status_code == 403

    # Owner can read and delete
    owner_read = await client.get(
        f"/api/chatbot/conversations/{conv_id}",
        headers=citizen_auth_headers,
    )
    assert owner_read.status_code == 200
    assert len(owner_read.json()["messages"]) == 2


@pytest.mark.asyncio
async def test_guest_chat_session_isolation_prevents_idor(client: AsyncClient):
    res1 = await client.post(
        "/api/chatbot/query",
        json={"query": "Passport application fee?", "language": "en"},
    )
    assert res1.status_code == 200
    conv_id = res1.json()["conversationId"]
    session_id = res1.json()["sessionId"]
    assert session_id

    # Missing or forged X-Chat-Session must fail
    no_sess = await client.get(f"/api/chatbot/conversations/{conv_id}")
    assert no_sess.status_code == 403

    bad_sess = await client.post(
        "/api/chatbot/query",
        json={"query": "Follow up", "conversationId": conv_id, "sessionId": "forged-session"},
    )
    assert bad_sess.status_code == 403

    # Valid guest session succeeds
    ok_sess = await client.post(
        "/api/chatbot/query",
        json={"query": "Follow up", "conversationId": conv_id, "sessionId": session_id},
    )
    assert ok_sess.status_code == 200


@pytest.mark.asyncio
async def test_chatbot_unmatched_query_does_not_default_to_pan(client: AsyncClient):
    res = await client.post(
        "/api/chatbot/query",
        json={"query": "quantum orbital rocket propulsion license", "language": "en"},
    )
    assert res.status_code == 200
    answer = res.json()["answer"]
    assert "could not find an exact match" in answer.lower()
    assert "Form 49A" not in answer


@pytest.mark.asyncio
async def test_admin_stats_reflect_real_db_counts_without_fabrication(
    client: AsyncClient, admin_auth_headers: dict
):
    stats_res = await client.get("/api/admin/stats", headers=admin_auth_headers)
    assert stats_res.status_code == 200
    data = stats_res.json()

    # Exact seeded fixture counts (2 users, 1 service, 1 document, 1 center, 0 queries)
    assert data["totalUsers"] == 2
    assert data["totalServices"] == 1
    assert data["totalDocuments"] == 1
    assert data["totalCenters"] == 1
    assert data["totalQueries"] == 0
    assert data["resolutionRate"] == 0.0
    assert data["queriesByMonth"] == []


@pytest.mark.asyncio
async def test_bookmark_nonexistent_service_rejected_and_audit_log_atomic(
    client: AsyncClient, citizen_auth_headers: dict, admin_auth_headers: dict
):
    bad_bookmark = await client.post(
        "/api/users/saved-services/does-not-exist",
        headers=citizen_auth_headers,
    )
    assert bad_bookmark.status_code == 404

    # Create service and verify audit log created atomically
    create_res = await client.post(
        "/api/services",
        json={
            "title": "Birth Certificate Test",
            "code": "TEST-BIRTH-09",
            "category": "certificates",
            "shortDescription": "Birth record",
            "fullDescription": "Full birth record procedure",
            "eligibility": ["All citizens"],
            "requiredDocuments": ["Hospital Report"],
            "processingTime": "5 days",
            "fee": "Free",
            "officialPortalUrl": "https://crsorgi.gov.in",
            "officialPortalName": "CRS India",
        },
        headers=admin_auth_headers,
    )
    assert create_res.status_code == 201
    created_id = create_res.json()["id"]

    logs_res = await client.get("/api/admin/logs", headers=admin_auth_headers)
    assert logs_res.status_code == 200
    assert any(
        log["action"] == "CREATE"
        and log["entityType"] == "SERVICE"
        and log["entityId"] == created_id
        for log in logs_res.json()
    )


@pytest.mark.asyncio
async def test_service_documents_relational_lookup(client: AsyncClient):
    res = await client.get("/api/services/test-pan-card/documents")
    assert res.status_code == 200
    docs = res.json()
    assert len(docs) == 1
    assert docs[0]["id"] == "test-doc-aadhaar"
    assert "test-pan-card" in docs[0]["serviceIds"]

