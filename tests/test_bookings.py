import pytest
from datetime import date, timedelta

from app.models import Booking, BookingStatus


@pytest.mark.asyncio
async def test_create_booking(client, test_room, test_guest, future_dates):
    check_in, check_out = future_dates
    response = await client.post(
        "/api/bookings",
        json={
            "guest_id": test_guest.id,
            "room_id": test_room.id,
            "check_in_date": str(check_in),
            "check_out_date": str(check_out),
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["room_id"] == test_room.id
    assert data["guest_id"] == test_guest.id
    assert data["status"] == "confirmed"


@pytest.mark.asyncio
async def test_create_booking_host_forbidden(client, test_room, test_host, future_dates):
    """Hosts cannot make bookings."""
    check_in, check_out = future_dates
    response = await client.post(
        "/api/bookings",
        json={
            "guest_id": test_host.id,
            "room_id": test_room.id,
            "check_in_date": str(check_in),
            "check_out_date": str(check_out),
        },
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_double_booking_prevented(client, test_room, test_guest, test_db, future_dates):
    """A room cannot be double-booked."""
    check_in, check_out = future_dates

    response1 = await client.post(
        "/api/bookings",
        json={
            "guest_id": test_guest.id,
            "room_id": test_room.id,
            "check_in_date": str(check_in),
            "check_out_date": str(check_out),
        },
    )
    assert response1.status_code == 201

    guest2_response = await client.post(
        "/api/users",
        json={
            "email": "guest2@example.com",
            "name": "Guest 2",
            "user_type": "guest",
        },
    )
    guest2_id = guest2_response.json()["id"]

    response2 = await client.post(
        "/api/bookings",
        json={
            "guest_id": guest2_id,
            "room_id": test_room.id,
            "check_in_date": str(check_in),
            "check_out_date": str(check_out),
        },
    )
    assert response2.status_code == 409
    assert "not available" in response2.json()["detail"].lower()


@pytest.mark.asyncio
async def test_guest_overlap_prevented(client, test_room, test_guest, test_host, test_db, future_dates):
    """A guest cannot have overlapping bookings."""
    check_in, check_out = future_dates

    response1 = await client.post(
        "/api/bookings",
        json={
            "guest_id": test_guest.id,
            "room_id": test_room.id,
            "check_in_date": str(check_in),
            "check_out_date": str(check_out),
        },
    )
    assert response1.status_code == 201

    room2_response = await client.post(
        "/api/rooms",
        json={
            "host_id": test_host.id,
            "city": "Los Angeles",
            "price": "100.00",
        },
    )
    room2_id = room2_response.json()["id"]

    response2 = await client.post(
        "/api/bookings",
        json={
            "guest_id": test_guest.id,
            "room_id": room2_id,
            "check_in_date": str(check_in + timedelta(days=2)),
            "check_out_date": str(check_out),
        },
    )
    assert response2.status_code == 409
    assert "overlap" in response2.json()["detail"].lower()


@pytest.mark.asyncio
async def test_cancel_booking_by_guest(client, test_room, test_guest, future_dates):
    check_in, check_out = future_dates

    create_response = await client.post(
        "/api/bookings",
        json={
            "guest_id": test_guest.id,
            "room_id": test_room.id,
            "check_in_date": str(check_in),
            "check_out_date": str(check_out),
        },
    )
    booking_id = create_response.json()["id"]

    cancel_response = await client.delete(
        f"/api/bookings/{booking_id}",
        params={"user_id": test_guest.id},
    )
    assert cancel_response.status_code == 200
    assert cancel_response.json()["status"] == "cancelled"


@pytest.mark.asyncio
async def test_cancel_booking_by_host(client, test_room, test_guest, test_host, future_dates):
    check_in, check_out = future_dates

    create_response = await client.post(
        "/api/bookings",
        json={
            "guest_id": test_guest.id,
            "room_id": test_room.id,
            "check_in_date": str(check_in),
            "check_out_date": str(check_out),
        },
    )
    booking_id = create_response.json()["id"]

    cancel_response = await client.delete(
        f"/api/bookings/{booking_id}",
        params={"user_id": test_host.id},
    )
    assert cancel_response.status_code == 200
    assert cancel_response.json()["status"] == "cancelled"


@pytest.mark.asyncio
async def test_cancel_booking_unauthorized(client, test_room, test_guest, future_dates):
    check_in, check_out = future_dates

    create_response = await client.post(
        "/api/bookings",
        json={
            "guest_id": test_guest.id,
            "room_id": test_room.id,
            "check_in_date": str(check_in),
            "check_out_date": str(check_out),
        },
    )
    booking_id = create_response.json()["id"]

    cancel_response = await client.delete(
        f"/api/bookings/{booking_id}",
        params={"user_id": 99999},
    )
    assert cancel_response.status_code == 403


@pytest.mark.asyncio
async def test_get_host_bookings(client, test_room, test_guest, test_host, future_dates):
    check_in, check_out = future_dates

    await client.post(
        "/api/bookings",
        json={
            "guest_id": test_guest.id,
            "room_id": test_room.id,
            "check_in_date": str(check_in),
            "check_out_date": str(check_out),
        },
    )

    response = await client.get(f"/api/bookings/hosts/{test_host.id}")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1


@pytest.mark.asyncio
async def test_get_guest_bookings(client, test_room, test_guest, future_dates):
    check_in, check_out = future_dates

    await client.post(
        "/api/bookings",
        json={
            "guest_id": test_guest.id,
            "room_id": test_room.id,
            "check_in_date": str(check_in),
            "check_out_date": str(check_out),
        },
    )

    response = await client.get(f"/api/bookings/guests/{test_guest.id}")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1


@pytest.mark.asyncio
async def test_room_available_after_cancellation(client, test_room, test_guest, test_db, future_dates):
    """After a booking is cancelled, the room should be available again."""
    check_in, check_out = future_dates

    create_response = await client.post(
        "/api/bookings",
        json={
            "guest_id": test_guest.id,
            "room_id": test_room.id,
            "check_in_date": str(check_in),
            "check_out_date": str(check_out),
        },
    )
    booking_id = create_response.json()["id"]

    await client.delete(
        f"/api/bookings/{booking_id}",
        params={"user_id": test_guest.id},
    )

    guest2_response = await client.post(
        "/api/users",
        json={
            "email": "guest3@example.com",
            "name": "Guest 3",
            "user_type": "guest",
        },
    )
    guest2_id = guest2_response.json()["id"]

    response = await client.post(
        "/api/bookings",
        json={
            "guest_id": guest2_id,
            "room_id": test_room.id,
            "check_in_date": str(check_in),
            "check_out_date": str(check_out),
        },
    )
    assert response.status_code == 201
