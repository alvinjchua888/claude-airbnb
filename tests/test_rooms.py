import pytest
from datetime import date, timedelta

from app.models import Room


@pytest.mark.asyncio
async def test_create_room(client, test_host):
    response = await client.post(
        "/api/rooms",
        json={
            "host_id": test_host.id,
            "city": "San Francisco",
            "price": "200.00",
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["city"] == "San Francisco"
    assert data["price"] == "200.00"
    assert data["is_active"] is True


@pytest.mark.asyncio
async def test_create_room_guest_forbidden(client, test_guest):
    response = await client.post(
        "/api/rooms",
        json={
            "host_id": test_guest.id,
            "city": "San Francisco",
            "price": "200.00",
        },
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_get_room(client, test_room):
    response = await client.get(f"/api/rooms/{test_room.id}")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == test_room.id
    assert data["city"] == "New York"


@pytest.mark.asyncio
async def test_get_room_not_found(client):
    response = await client.get("/api/rooms/99999")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_search_rooms(client, test_room, future_dates):
    check_in, check_out = future_dates
    response = await client.get(
        "/api/rooms/search",
        params={
            "city": "New York",
            "check_in_date": str(check_in),
            "check_out_date": str(check_out),
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["id"] == test_room.id


@pytest.mark.asyncio
async def test_search_rooms_wrong_city(client, test_room, future_dates):
    check_in, check_out = future_dates
    response = await client.get(
        "/api/rooms/search",
        params={
            "city": "Los Angeles",
            "check_in_date": str(check_in),
            "check_out_date": str(check_out),
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 0


@pytest.mark.asyncio
async def test_search_rooms_invalid_dates(client, test_room):
    check_in = date.today() + timedelta(days=15)
    check_out = date.today() + timedelta(days=10)
    response = await client.get(
        "/api/rooms/search",
        params={
            "city": "New York",
            "check_in_date": str(check_in),
            "check_out_date": str(check_out),
        },
    )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_deactivate_room(client, test_room, test_host):
    response = await client.delete(
        f"/api/rooms/{test_room.id}",
        params={"host_id": test_host.id},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["is_active"] is False
