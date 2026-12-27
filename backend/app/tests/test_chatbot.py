import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_chatbot_english_pan_message(client: AsyncClient):
    payload = {
        "message": "What documents are needed for PAN Card?",
        "language": "en",
        "conversation_id": None,
    }
    response = await client.post("/api/chatbot/message", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "answer" in data
    assert "PAN" in data["answer"]
    assert data["language"] == "en"
    assert "conversationId" in data
    assert "disclaimer" in data
    assert len(data["sources"]) >= 1


@pytest.mark.asyncio
async def test_chatbot_hindi_response(client: AsyncClient):
    payload = {
        "message": "पैन कार्ड के लिए क्या दस्तावेज चाहिए?",
        "language": "hi",
    }
    response = await client.post("/api/chatbot/message", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["language"] == "hi"
    assert "दस्तावेज़" in data["answer"] or "पैन" in data["answer"]


@pytest.mark.asyncio
async def test_chatbot_tamil_response(client: AsyncClient):
    payload = {
        "message": "பான் கார்டு எடுக்க என்ன ஆவணங்கள் தேவை?",
        "language": "ta",
    }
    response = await client.post("/api/chatbot/message", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["language"] == "ta"
    assert "பான்" in data["answer"] or "ஆவணங்கள்" in data["answer"]


@pytest.mark.asyncio
async def test_chatbot_frontend_query_endpoint(client: AsyncClient):
    payload = {
        "query": "How to update address in Aadhaar?",
        "language": "en",
    }
    response = await client.post("/api/chatbot/query", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "Aadhaar" in data["answer"]


@pytest.mark.asyncio
async def test_chatbot_missing_message_fails(client: AsyncClient):
    payload = {
        "language": "en",
    }
    response = await client.post("/api/chatbot/message", json=payload)
    assert response.status_code == 422
