import getpass
import sys
from pathlib import Path

# Ensure backend/ is on sys.path when executed directly
BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.security import hash_password
from app.database import Base, SessionLocal, engine
from app.models.user import User


def create_or_promote_admin(
    input_fn=input,
    password_fn=getpass.getpass,
    session_factory=SessionLocal,
) -> None:
    Base.metadata.create_all(bind=engine)

    email = input_fn("Admin email: ").strip()
    if not email or "@" not in email:
        print("Error: A valid email address is required.")
        return

    db = session_factory()
    try:
        existing_user = db.query(User).filter(User.email == email).first()
        if existing_user:
            if existing_user.role == "ADMIN":
                print(f"User '{email}' is already an ADMIN.")
                return

            confirm = input_fn(
                f"User '{email}' already exists with role '{existing_user.role}'. "
                "Promote to ADMIN? [y/N]: "
            ).strip().lower()
            if confirm in ("y", "yes"):
                existing_user.role = "ADMIN"
                db.commit()
                print(f"User '{email}' has been promoted to ADMIN.")
            else:
                print("Promotion cancelled.")
            return

        name = input_fn("Admin name: ").strip()
        if not name:
            print("Error: Name is required.")
            return

        password = password_fn("Admin password: ")
        if len(password) < 6:
            print("Error: Password must be at least 6 characters.")
            return

        confirm_password = password_fn("Confirm password: ")
        if password != confirm_password:
            print("Error: Passwords do not match.")
            return

        admin = User(
            name=name,
            email=email,
            password_hash=hash_password(password),
            role="ADMIN",
        )
        db.add(admin)
        db.commit()
        print(f"ADMIN account created for '{email}'.")
    finally:
        db.close()


if __name__ == "__main__":
    create_or_promote_admin()
