from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.security import hash_password, verify_password
from app.database import Base
from app.models.user import User
from scripts.create_admin import create_or_promote_admin


TEST_DATABASE_URL = "sqlite://"
test_engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


def setup_function():
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)


def test_create_new_admin():
    inputs = iter(["admin@example.com", "Site Admin"])
    passwords = iter(["StrongPass123", "StrongPass123"])

    create_or_promote_admin(
        input_fn=lambda _: next(inputs),
        password_fn=lambda _: next(passwords),
        session_factory=TestingSessionLocal,
    )

    db = TestingSessionLocal()
    try:
        user = db.query(User).filter(User.email == "admin@example.com").first()
        assert user is not None
        assert user.name == "Site Admin"
        assert user.role == "ADMIN"
        assert verify_password("StrongPass123", user.password_hash)
    finally:
        db.close()


def test_promote_existing_user_confirmed():
    db = TestingSessionLocal()
    try:
        db.add(
            User(
                name="Normal User",
                email="user@example.com",
                password_hash=hash_password("UserPass123"),
                role="USER",
            )
        )
        db.commit()
    finally:
        db.close()

    inputs = iter(["user@example.com", "y"])
    create_or_promote_admin(
        input_fn=lambda _: next(inputs),
        password_fn=lambda _: "",
        session_factory=TestingSessionLocal,
    )

    db = TestingSessionLocal()
    try:
        user = db.query(User).filter(User.email == "user@example.com").first()
        assert user is not None
        assert user.role == "ADMIN"
    finally:
        db.close()


def test_promote_existing_user_declined():
    db = TestingSessionLocal()
    try:
        db.add(
            User(
                name="Normal User",
                email="user@example.com",
                password_hash=hash_password("UserPass123"),
                role="USER",
            )
        )
        db.commit()
    finally:
        db.close()

    inputs = iter(["user@example.com", "n"])
    create_or_promote_admin(
        input_fn=lambda _: next(inputs),
        password_fn=lambda _: "",
        session_factory=TestingSessionLocal,
    )

    db = TestingSessionLocal()
    try:
        user = db.query(User).filter(User.email == "user@example.com").first()
        assert user is not None
        assert user.role == "USER"
    finally:
        db.close()
