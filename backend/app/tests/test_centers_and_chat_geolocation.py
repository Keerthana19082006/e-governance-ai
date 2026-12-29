import json
import httpx
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.config import settings
from app.models.center import ServiceCenter
from app.services import ai_provider_manager as pm_mod
from app.services.center_service import calculate_haversine_distance

_ORIG_ASYNC_CLIENT = httpx.AsyncClient


@pytest.mark.asyncio
async def test_haversine_distance_nearest_first_and_missing_hours(
    client: AsyncClient, db_session: AsyncSession
):
    # Fixture already seeds test-cnt-1 at Chennai Central (13.0827, 80.2707).
    # Add closer Madurai center, distant New Delhi center, and center with missing hours/phone.
    db_session.add_all(
        [
            ServiceCenter(
                id="test-cnt-madurai-near",
                name="Madurai Civic Seva Center",
                type="eseva",
                address="Anna Nagar Main Road",
                city="Madurai",
                state="Tamil Nadu",
                pincode="625020",
                lat=9.9252,
                lng=78.1198,
                phone="",
                email=None,
                opening_hours="",
                working_days="",
                services_offered=["Income Certificate"],
                is_active=True,
            ),
            ServiceCenter(
                id="test-cnt-madurai-outer",
                name="Thirumangalam Taluk CSC",
                type="csc",
                address="Main Bazaar, Thirumangalam",
                city="Thirumangalam",
                state="Tamil Nadu",
                pincode="625706",
                lat=9.8235,
                lng=77.9866,
                phone="+91 4549 280000",
                email="csc.tmgm@gov.in",
                opening_hours="09:30 AM - 05:00 PM",
                working_days="Monday to Friday",
                services_offered=["PAN Card"],
                is_active=True,
            ),
            ServiceCenter(
                id="test-cnt-delhi-far",
                name="Common Service Centre (CSC e-Governance) - CP",
                type="csc",
                address="Connaught Place",
                city="New Delhi",
                state="Delhi",
                pincode="110001",
                lat=28.6315,
                lng=77.2167,
                phone="+91 11 2341 8762",
                email=None,
                opening_hours="09:30 AM - 06:00 PM",
                working_days="Monday to Saturday",
                services_offered=["PAN Card"],
                is_active=True,
            ),
        ]
    )
    await db_session.commit()

    # Exact Haversine sanity check (~17 km between Madurai 9.9252,78.1198 and Thirumangalam 9.8235,77.9866)
    expected_dist = calculate_haversine_distance(9.9260, 78.1200, 9.9252, 78.1198)
    assert expected_dist < 1.0

    # Nearby lookup around Madurai sorts nearest-first and excludes distant Delhi & Chennai
    res = await client.get("/api/centers/nearby?latitude=9.9260&longitude=78.1200&radius=50")
    assert res.status_code == 200
    data = res.json()
    assert [c["id"] for c in data] == ["test-cnt-madurai-near", "test-cnt-madurai-outer"]
    assert data[0]["distanceKm"] < data[1]["distanceKm"]
    assert data[0]["openingHours"] is None
    assert data[0]["phone"] is None

    # No centers in remote ocean coordinates -> empty list, never distant Delhi
    empty_res = await client.get("/api/centers/nearby?latitude=0.0&longitude=0.0&radius=50")
    assert empty_res.status_code == 200
    assert empty_res.json() == []


@pytest.mark.asyncio
async def test_invalid_coordinates_rejected_across_center_and_chat_endpoints(client: AsyncClient):
    assert (await client.get("/api/centers/nearby?latitude=95&longitude=80")).status_code == 422
    assert (await client.get("/api/centers/nearby?latitude=13&longitude=200")).status_code == 422
    assert (await client.get("/api/centers?latitude=13.08")).status_code == 422

    bad_chat = await client.post(
        "/api/chatbot/query",
        json={"query": "Find nearby centers", "latitude": 120.0, "longitude": 80.0},
    )
    assert bad_chat.status_code == 422

    partial_chat = await client.post(
        "/api/chatbot/query",
        json={"query": "Find nearby centers", "latitude": 13.08},
    )
    assert partial_chat.status_code == 422


@pytest.mark.asyncio
async def test_chatbot_nearby_centers_geolocation_manual_fallback_and_no_delhi_default(
    client: AsyncClient, db_session: AsyncSession, monkeypatch
):
    db_session.add(
        ServiceCenter(
            id="test-cnt-delhi-cp",
            name="Common Service Centre (CSC e-Governance) - CP",
            type="csc",
            address="Inner Circle, Connaught Place",
            city="New Delhi",
            state="Delhi",
            pincode="110001",
            lat=28.6315,
            lng=77.2167,
            phone="+91 11 2341 8762",
            email=None,
            opening_hours="09:30 AM - 06:00 PM",
            working_days="Monday to Saturday",
            services_offered=["PAN Card"],
            is_active=True,
        )
    )
    await db_session.commit()

    # 1. Without coordinates or manual city -> must request location, NEVER return New Delhi
    no_loc_res = await client.post(
        "/api/chatbot/query",
        json={"query": "Find nearby government service centers.", "language": "en"},
    )
    assert no_loc_res.status_code == 200
    no_loc_data = no_loc_res.json()
    assert no_loc_data["locationStatus"] == "location_required"
    assert no_loc_data["nearbyCenters"] == []
    assert "new delhi" not in no_loc_data["answer"].lower()
    assert "connaught place" not in no_loc_data["answer"].lower()

    # 2. With Chennai coordinates + AI provider enabled -> grounded RAG passes Chennai, excludes Delhi
    monkeypatch.setattr(settings, "GEMINI_API_KEY_1", "AIzaCenterTestKey111")
    captured_prompts = []

    def gemini_handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8"))
        captured_prompts.append(body["systemInstruction"]["parts"][0]["text"])
        return httpx.Response(
            200,
            json={
                "candidates": [
                    {
                        "content": {
                            "parts": [
                                {
                                    "text": "Closest center is Chennai Central Aadhaar Kendra (~0.0 km)."
                                }
                            ]
                        }
                    }
                ]
            },
        )

    transport = httpx.MockTransport(gemini_handler)
    monkeypatch.setattr(
        pm_mod.httpx,
        "AsyncClient",
        lambda *args, **kwargs: _ORIG_ASYNC_CLIENT(*args, **{**kwargs, "transport": transport}),
    )

    geo_res = await client.post(
        "/api/chatbot/query",
        json={
            "query": "Find nearby government service centers.",
            "language": "en",
            "latitude": 13.0827,
            "longitude": 80.2707,
            "radiusKm": 25,
        },
    )
    assert geo_res.status_code == 200
    geo_data = geo_res.json()
    assert geo_data["locationStatus"] == "coordinates_matched"
    assert len(geo_data["nearbyCenters"]) == 1
    assert geo_data["nearbyCenters"][0]["city"] == "Chennai"
    assert geo_data["nearbyCenters"][0]["distanceKm"] == 0.0
    assert "Chennai Central Aadhaar Kendra" in captured_prompts[0]
    assert "Connaught Place" not in captured_prompts[0]

    # 3. Coordinates in location with no centers -> coordinates_no_nearby, never Delhi fallback
    empty_geo_res = await client.post(
        "/api/chatbot/query",
        json={
            "query": "Find nearby government service centers.",
            "language": "en",
            "latitude": 22.5726,
            "longitude": 88.3639,
            "radiusKm": 25,
        },
    )
    assert empty_geo_res.status_code == 200
    assert empty_geo_res.json()["locationStatus"] == "coordinates_no_nearby"
    assert empty_geo_res.json()["nearbyCenters"] == []
    assert "connaught place" not in empty_geo_res.json()["answer"].lower()

    # 4. Manual city / PIN code fallback matches Chennai cleanly
    manual_res = await client.post(
        "/api/chatbot/query",
        json={
            "query": "Find centers near 600002",
            "language": "en",
            "locationQuery": "600002",
        },
    )
    assert manual_res.status_code == 200
    manual_data = manual_res.json()
    assert manual_data["locationStatus"] == "manual_query_matched"
    assert [c["id"] for c in manual_data["nearbyCenters"]] == ["test-cnt-1"]

