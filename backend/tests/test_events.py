from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.database import Base, get_db
from app.models.user import User
from app.core.security import hash_password, create_access_token


TEST_DATABASE_URL = "sqlite://"

test_engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

TestingSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=test_engine,
)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


def setup_function():
    app.dependency_overrides[get_db] = override_get_db
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)


client = TestClient(app)


def create_user_and_token(role: str = "USER", email: str = "user@example.com") -> str:
    db = TestingSessionLocal()
    try:
        user = User(
            name=f"Test {role}",
            email=email,
            password_hash=hash_password("StrongPass123"),
            role=role,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        return create_access_token(user.id, user.role)
    finally:
        db.close()


def future_iso(days: int = 5) -> str:
    return (datetime.now(timezone.utc) + timedelta(days=days)).replace(
        tzinfo=None, microsecond=0
    ).isoformat()


def past_iso(days: int = 5) -> str:
    return (datetime.now(timezone.utc) - timedelta(days=days)).replace(
        tzinfo=None, microsecond=0
    ).isoformat()


def test_create_event_admin_success():
    token = create_user_and_token(role="ADMIN", email="admin@example.com")
    response = client.post(
        "/api/events",
        json={
            "event_code": "EVT-001",
            "name": "Rock Concert",
            "venue": "City Arena",
            "category": "Music",
            "event_date": future_iso(10),
            "ticket_price": 49.99,
            "total_seats": 100,
            "available_seats": 100,
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 201
    data = response.json()
    assert data["event_code"] == "EVT-001"
    assert data["name"] == "Rock Concert"
    assert data["available_seats"] == 100


def test_create_event_non_admin_forbidden():
    token = create_user_and_token(role="USER", email="user@example.com")
    response = client.post(
        "/api/events",
        json={
            "event_code": "EVT-002",
            "name": "Jazz Night",
            "venue": "Blue Note",
            "category": "Music",
            "event_date": future_iso(5),
            "ticket_price": 30.00,
            "total_seats": 50,
            "available_seats": 50,
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 403


def test_create_event_unauthenticated():
    response = client.post(
        "/api/events",
        json={
            "event_code": "EVT-003",
            "name": "Tech Conf",
            "venue": "Convention Center",
            "category": "Tech",
            "event_date": future_iso(5),
            "ticket_price": 99.00,
            "total_seats": 200,
            "available_seats": 200,
        },
    )
    assert response.status_code == 401


def test_create_event_duplicate_code():
    token = create_user_and_token(role="ADMIN", email="admin@example.com")
    payload = {
        "event_code": "EVT-DUP",
        "name": "Event One",
        "venue": "Hall A",
        "category": "Tech",
        "event_date": future_iso(5),
        "ticket_price": 25.00,
        "total_seats": 50,
        "available_seats": 50,
    }
    res1 = client.post(
        "/api/events", json=payload, headers={"Authorization": f"Bearer {token}"}
    )
    assert res1.status_code == 201

    res2 = client.post(
        "/api/events", json=payload, headers={"Authorization": f"Bearer {token}"}
    )
    assert res2.status_code == 409


def test_create_event_validation_errors():
    token = create_user_and_token(role="ADMIN", email="admin@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    # Negative ticket_price
    res_price = client.post(
        "/api/events",
        json={
            "event_code": "EVT-BAD1",
            "name": "Bad Price",
            "venue": "Hall A",
            "category": "Tech",
            "event_date": future_iso(5),
            "ticket_price": -10,
            "total_seats": 50,
            "available_seats": 50,
        },
        headers=headers,
    )
    assert res_price.status_code == 422

    # Negative total_seats
    res_seats = client.post(
        "/api/events",
        json={
            "event_code": "EVT-BAD2",
            "name": "Bad Seats",
            "venue": "Hall A",
            "category": "Tech",
            "event_date": future_iso(5),
            "ticket_price": 10,
            "total_seats": -5,
            "available_seats": 0,
        },
        headers=headers,
    )
    assert res_seats.status_code == 422

    # available_seats > total_seats
    res_avail = client.post(
        "/api/events",
        json={
            "event_code": "EVT-BAD3",
            "name": "Too Many Avail",
            "venue": "Hall A",
            "category": "Tech",
            "event_date": future_iso(5),
            "ticket_price": 10,
            "total_seats": 50,
            "available_seats": 60,
        },
        headers=headers,
    )
    assert res_avail.status_code == 422


def test_get_upcoming_events():
    token = create_user_and_token(role="ADMIN", email="admin@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    client.post(
        "/api/events",
        json={
            "event_code": "EVT-PAST",
            "name": "Past Event",
            "venue": "Old Hall",
            "category": "Music",
            "event_date": past_iso(3),
            "ticket_price": 20.00,
            "total_seats": 50,
            "available_seats": 50,
        },
        headers=headers,
    )
    client.post(
        "/api/events",
        json={
            "event_code": "EVT-FUTURE",
            "name": "Future Event",
            "venue": "New Hall",
            "category": "Music",
            "event_date": future_iso(7),
            "ticket_price": 20.00,
            "total_seats": 50,
            "available_seats": 50,
        },
        headers=headers,
    )

    response = client.get("/api/events")
    assert response.status_code == 200
    events = response.json()
    codes = [e["event_code"] for e in events]
    assert "EVT-FUTURE" in codes
    assert "EVT-PAST" not in codes


def test_search_events():
    token = create_user_and_token(role="ADMIN", email="admin@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    target_date = future_iso(10)
    date_only = target_date.split("T")[0]

    client.post(
        "/api/events",
        json={
            "event_code": "EVT-S1",
            "name": "PyCon India",
            "venue": "Bangalore Palace",
            "category": "Tech",
            "event_date": target_date,
            "ticket_price": 50.00,
            "total_seats": 200,
            "available_seats": 200,
        },
        headers=headers,
    )
    client.post(
        "/api/events",
        json={
            "event_code": "EVT-S2",
            "name": "Indie Music Fest",
            "venue": "Mumbai Grounds",
            "category": "Music",
            "event_date": future_iso(15),
            "ticket_price": 150.00,
            "total_seats": 500,
            "available_seats": 500,
        },
        headers=headers,
    )

    # Search by name
    res = client.get("/api/events/search?name=PyCon")
    assert res.status_code == 200
    assert len(res.json()) == 1
    assert res.json()[0]["event_code"] == "EVT-S1"

    # Search by venue
    res = client.get("/api/events/search?venue=Mumbai")
    assert res.status_code == 200
    assert len(res.json()) == 1
    assert res.json()[0]["event_code"] == "EVT-S2"

    # Search by category
    res = client.get("/api/events/search?category=Tech")
    assert res.status_code == 200
    assert len(res.json()) == 1
    assert res.json()[0]["event_code"] == "EVT-S1"

    # Search by date
    res = client.get(f"/api/events/search?date={date_only}")
    assert res.status_code == 200
    assert len(res.json()) == 1
    assert res.json()[0]["event_code"] == "EVT-S1"

    # Search by max price
    res = client.get("/api/events/search?price=60")
    assert res.status_code == 200
    assert len(res.json()) == 1
    assert res.json()[0]["event_code"] == "EVT-S1"


def test_update_event_admin_and_permissions():
    admin_token = create_user_and_token(role="ADMIN", email="admin@example.com")
    user_token = create_user_and_token(role="USER", email="user@example.com")

    create_res = client.post(
        "/api/events",
        json={
            "event_code": "EVT-UPD",
            "name": "Original Name",
            "venue": "Original Venue",
            "category": "Tech",
            "event_date": future_iso(5),
            "ticket_price": 40.00,
            "total_seats": 100,
            "available_seats": 100,
        },
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    event_id = create_res.json()["id"]

    # Non-admin forbidden
    res_user = client.put(
        f"/api/events/{event_id}",
        json={"name": "Hacked Name"},
        headers={"Authorization": f"Bearer {user_token}"},
    )
    assert res_user.status_code == 403

    # Admin update
    res_admin = client.put(
        f"/api/events/{event_id}",
        json={"name": "Updated Name", "ticket_price": 55.00},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert res_admin.status_code == 200
    assert res_admin.json()["name"] == "Updated Name"
    assert float(res_admin.json()["ticket_price"]) == 55.00

    # Not found
    res_404 = client.put(
        "/api/events/99999",
        json={"name": "Missing"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert res_404.status_code == 404


def test_delete_event_admin_and_permissions():
    admin_token = create_user_and_token(role="ADMIN", email="admin@example.com")
    user_token = create_user_and_token(role="USER", email="user@example.com")

    create_res = client.post(
        "/api/events",
        json={
            "event_code": "EVT-DEL",
            "name": "To Delete",
            "venue": "Hall B",
            "category": "Art",
            "event_date": future_iso(5),
            "ticket_price": 15.00,
            "total_seats": 30,
            "available_seats": 30,
        },
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    event_id = create_res.json()["id"]

    # Non-admin forbidden
    res_user = client.delete(
        f"/api/events/{event_id}",
        headers={"Authorization": f"Bearer {user_token}"},
    )
    assert res_user.status_code == 403

    # Admin delete
    res_admin = client.delete(
        f"/api/events/{event_id}",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert res_admin.status_code == 200

    # Delete again -> 404
    res_404 = client.delete(
        f"/api/events/{event_id}",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert res_404.status_code == 404
