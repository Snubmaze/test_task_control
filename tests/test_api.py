import uuid

import pytest

VALID_PAYLOAD = {
    "name": "Pavel",
    "datetime": "2026-07-01T10:00:00Z",
    "service_type": "meeting",
}


async def test_create_booking_returns_201_and_pending(client):
    resp = await client.post("/bookings", json=VALID_PAYLOAD)
    assert resp.status_code == 201
    body = resp.json()
    assert body["status"] == "pending"
    assert body["name"] == "Pavel"
    assert body["service_type"] == "meeting"
    assert uuid.UUID(body["id"])


@pytest.mark.parametrize(
    "payload",
    [
        {"name": "", "datetime": "2026-07-01T10:00:00Z", "service_type": "meeting"},
        {"name": "X", "datetime": "not-a-date", "service_type": "meeting"},
        {"name": "X", "datetime": "2026-07-01T10:00:00Z", "service_type": "spaceship"},
        {"datetime": "2026-07-01T10:00:00Z", "service_type": "meeting"},
    ],
)
async def test_create_booking_invalid_returns_422(client, payload):
    resp = await client.post("/bookings", json=payload)
    assert resp.status_code == 422


async def test_get_booking_found_and_not_found(client):
    created = (await client.post("/bookings", json=VALID_PAYLOAD)).json()

    ok = await client.get(f"/bookings/{created['id']}")
    assert ok.status_code == 200
    assert ok.json()["id"] == created["id"]

    missing = await client.get(f"/bookings/{uuid.uuid4()}")
    assert missing.status_code == 404


async def test_list_filter_and_pagination(client):
    for _ in range(3):
        await client.post("/bookings", json=VALID_PAYLOAD)

    pending = await client.get("/bookings", params={"status": "pending"})
    assert pending.status_code == 200
    assert pending.json()["total"] == 3
    assert len(pending.json()["items"]) == 3

    confirmed = await client.get("/bookings", params={"status": "confirmed"})
    assert confirmed.json()["total"] == 0

    page = await client.get("/bookings", params={"limit": 2, "offset": 0})
    assert len(page.json()["items"]) == 2
    assert page.json()["total"] == 3
    assert page.json()["limit"] == 2


async def test_delete_pending_then_404_on_repeat(client):
    created = (await client.post("/bookings", json=VALID_PAYLOAD)).json()

    deleted = await client.delete(f"/bookings/{created['id']}")
    assert deleted.status_code == 204

    again = await client.delete(f"/bookings/{created['id']}")
    assert again.status_code == 404


async def test_delete_non_pending_returns_409(client, api_db):
    created = (await client.post("/bookings", json=VALID_PAYLOAD)).json()

    from app.crud import get_booking

    async with api_db() as db:
        booking = await get_booking(db, created["id"])
        booking.status = "confirmed"
        await db.commit()

    resp = await client.delete(f"/bookings/{created['id']}")
    assert resp.status_code == 409
