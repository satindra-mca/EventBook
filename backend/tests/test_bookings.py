from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from decimal import Decimal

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


def create_sample_event(
    admin_token: str,
    event_code: str = "EVT-100",
    total_seats: int = 10,
    ticket_price: float = 25.50,
    event_date: str | None = None,
) -> dict:
    res = client.post(
        "/api/events",
        json={
            "event_code": event_code,
            "name": "Sample Event",
            "venue": "Main Hall",
            "category": "Music",
            "event_date": event_date or future_iso(5),
            "ticket_price": ticket_price,
            "total_seats": total_seats,
            "available_seats": total_seats,
        },
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert res.status_code == 201
    return res.json()


# --- Auth & Authorization ---


def test_unauthenticated_booking_rejected():
    res = client.post("/api/events/1/book", json={"tickets": 1})
    assert res.status_code == 401


def test_invalid_jwt_rejected():
    res = client.post(
        "/api/events/1/book",
        json={"tickets": 1},
        headers={"Authorization": "Bearer invalid.token.here"},
    )
    assert res.status_code == 401


def test_user_cannot_register_as_admin():
    res = client.post(
        "/api/auth/register",
        json={
            "name": "Sneaky User",
            "email": "sneaky@example.com",
            "password": "StrongPass123",
            "role": "ADMIN",
        },
    )
    assert res.status_code == 201
    assert res.json()["role"] == "USER"


# --- Booking ---


def test_successful_booking_and_price_snapshot():
    admin_token = create_user_and_token(role="ADMIN", email="admin@example.com")
    user_token = create_user_and_token(role="USER", email="user@example.com")
    event = create_sample_event(admin_token, total_seats=10, ticket_price=25.50)

    res = client.post(
        f"/api/events/{event['id']}/book",
        json={"tickets": 3},
        headers={"Authorization": f"Bearer {user_token}"},
    )
    assert res.status_code == 201
    data = res.json()
    assert data["tickets"] == 3
    assert Decimal(str(data["ticket_price"])) == Decimal("25.50")
    assert Decimal(str(data["total_price"])) == Decimal("76.50")
    assert data["status"] == "CONFIRMED"

    # Verify available seats decreased
    events_res = client.get("/api/events")
    assert events_res.json()[0]["available_seats"] == 7

    # Update event price and verify booking snapshot is unchanged
    client.put(
        f"/api/events/{event['id']}",
        json={"ticket_price": 99.00},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    my_bookings = client.get(
        "/api/bookings/me", headers={"Authorization": f"Bearer {user_token}"}
    ).json()
    assert Decimal(str(my_bookings[0]["ticket_price"])) == Decimal("25.50")
    assert Decimal(str(my_bookings[0]["total_price"])) == Decimal("76.50")


def test_booking_invalid_ticket_quantity():
    admin_token = create_user_and_token(role="ADMIN", email="admin@example.com")
    user_token = create_user_and_token(role="USER", email="user@example.com")
    event = create_sample_event(admin_token)

    for bad_qty in (0, -2):
        res = client.post(
            f"/api/events/{event['id']}/book",
            json={"tickets": bad_qty},
            headers={"Authorization": f"Bearer {user_token}"},
        )
        assert res.status_code == 422


def test_booking_insufficient_seats():
    admin_token = create_user_and_token(role="ADMIN", email="admin@example.com")
    user_token = create_user_and_token(role="USER", email="user@example.com")
    event = create_sample_event(admin_token, total_seats=2)

    res = client.post(
        f"/api/events/{event['id']}/book",
        json={"tickets": 3},
        headers={"Authorization": f"Bearer {user_token}"},
    )
    assert res.status_code == 409


def test_booking_past_event_rejected():
    admin_token = create_user_and_token(role="ADMIN", email="admin@example.com")
    user_token = create_user_and_token(role="USER", email="user@example.com")
    event = create_sample_event(admin_token, event_date=past_iso(2))

    res = client.post(
        f"/api/events/{event['id']}/book",
        json={"tickets": 1},
        headers={"Authorization": f"Bearer {user_token}"},
    )
    assert res.status_code == 400


def test_concurrent_booking_cannot_oversell(tmp_path):
    db_file = tmp_path / "concurrent.db"
    conc_engine = create_engine(
        f"sqlite:///{db_file}",
        connect_args={"check_same_thread": False, "timeout": 15},
    )
    ConcSession = sessionmaker(autocommit=False, autoflush=False, bind=conc_engine)
    Base.metadata.create_all(bind=conc_engine)

    def override_conc_db():
        db = ConcSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_conc_db

    db = ConcSession()
    try:
        admin = User(
            name="Admin",
            email="admin@example.com",
            password_hash=hash_password("StrongPass123"),
            role="ADMIN",
        )
        db.add(admin)
        db.flush()
        admin_token = create_access_token(admin.id, admin.role)

        tokens = []
        for i in range(5):
            u = User(
                name=f"User {i}",
                email=f"u{i}@example.com",
                password_hash=hash_password("StrongPass123"),
                role="USER",
            )
            db.add(u)
            db.flush()
            tokens.append(create_access_token(u.id, u.role))
        db.commit()
    finally:
        db.close()

    event = create_sample_event(admin_token, total_seats=2)

    def attempt_book(tok: str) -> int:
        r = client.post(
            f"/api/events/{event['id']}/book",
            json={"tickets": 1},
            headers={"Authorization": f"Bearer {tok}"},
        )
        return r.status_code

    with ThreadPoolExecutor(max_workers=5) as executor:
        statuses = list(executor.map(attempt_book, tokens))

    assert statuses.count(201) == 2
    assert statuses.count(409) == 3

    events_res = client.get("/api/events")
    assert events_res.json()[0]["available_seats"] == 0


# --- My Bookings ---


def test_my_bookings_isolation_and_empty():
    admin_token = create_user_and_token(role="ADMIN", email="admin@example.com")
    user1_token = create_user_and_token(role="USER", email="u1@example.com")
    user2_token = create_user_and_token(role="USER", email="u2@example.com")
    event = create_sample_event(admin_token, total_seats=10)

    # Empty list
    empty_res = client.get(
        "/api/bookings/me", headers={"Authorization": f"Bearer {user1_token}"}
    )
    assert empty_res.status_code == 200
    assert empty_res.json() == []

    # User 1 books
    client.post(
        f"/api/events/{event['id']}/book",
        json={"tickets": 2},
        headers={"Authorization": f"Bearer {user1_token}"},
    )

    # User 2 still sees empty
    u2_res = client.get(
        "/api/bookings/me", headers={"Authorization": f"Bearer {user2_token}"}
    )
    assert u2_res.status_code == 200
    assert u2_res.json() == []

    # User 1 sees their booking with event details
    u1_res = client.get(
        "/api/bookings/me", headers={"Authorization": f"Bearer {user1_token}"}
    )
    assert u1_res.status_code == 200
    bookings = u1_res.json()
    assert len(bookings) == 1
    assert bookings[0]["event"]["event_code"] == "EVT-100"
    assert bookings[0]["tickets"] == 2
    assert bookings[0]["status"] == "CONFIRMED"


# --- Cancellation ---


def test_cancel_booking_owner_and_idempotency():
    admin_token = create_user_and_token(role="ADMIN", email="admin@example.com")
    user1_token = create_user_and_token(role="USER", email="u1@example.com")
    user2_token = create_user_and_token(role="USER", email="u2@example.com")
    event = create_sample_event(admin_token, total_seats=5)

    book_res = client.post(
        f"/api/events/{event['id']}/book",
        json={"tickets": 2},
        headers={"Authorization": f"Bearer {user1_token}"},
    )
    booking_id = book_res.json()["id"]

    # Another user cannot cancel
    other_res = client.post(
        f"/api/bookings/{booking_id}/cancel",
        headers={"Authorization": f"Bearer {user2_token}"},
    )
    assert other_res.status_code == 403

    # Owner can cancel
    cancel_res = client.post(
        f"/api/bookings/{booking_id}/cancel",
        headers={"Authorization": f"Bearer {user1_token}"},
    )
    assert cancel_res.status_code == 200
    assert cancel_res.json()["status"] == "CANCELLED"

    # Seats restored
    assert client.get("/api/events").json()[0]["available_seats"] == 5

    # Already cancelled cannot be cancelled again
    dup_cancel = client.post(
        f"/api/bookings/{booking_id}/cancel",
        headers={"Authorization": f"Bearer {user1_token}"},
    )
    assert dup_cancel.status_code == 400
    assert client.get("/api/events").json()[0]["available_seats"] == 5


def test_cancel_booking_after_event_started_rejected():
    admin_token = create_user_and_token(role="ADMIN", email="admin@example.com")
    user_token = create_user_and_token(role="USER", email="u1@example.com")
    event = create_sample_event(admin_token, total_seats=5, event_date=future_iso(2))

    book_res = client.post(
        f"/api/events/{event['id']}/book",
        json={"tickets": 1},
        headers={"Authorization": f"Bearer {user_token}"},
    )
    booking_id = book_res.json()["id"]

    # Move event_date to the past
    client.put(
        f"/api/events/{event['id']}",
        json={"event_date": past_iso(1)},
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    cancel_res = client.post(
        f"/api/bookings/{booking_id}/cancel",
        headers={"Authorization": f"Bearer {user_token}"},
    )
    assert cancel_res.status_code == 400


# --- Admin Seat Management ---


def test_admin_add_seats():
    admin_token = create_user_and_token(role="ADMIN", email="admin@example.com")
    user_token = create_user_and_token(role="USER", email="user@example.com")
    event = create_sample_event(admin_token, total_seats=10)

    # Normal user forbidden
    res_user = client.post(
        f"/api/events/{event['id']}/add-seats",
        json={"seats": 20},
        headers={"Authorization": f"Bearer {user_token}"},
    )
    assert res_user.status_code == 403

    # Zero and negative seats rejected
    for bad in (0, -5):
        res_bad = client.post(
            f"/api/events/{event['id']}/add-seats",
            json={"seats": bad},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert res_bad.status_code == 422

    # Admin adds seats
    res_ok = client.post(
        f"/api/events/{event['id']}/add-seats",
        json={"seats": 50},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert res_ok.status_code == 200
    assert res_ok.json()["total_seats"] == 60
    assert res_ok.json()["available_seats"] == 60
