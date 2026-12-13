
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    Integer, String, DateTime, Numeric, CheckConstraint
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Event(Base):
    __tablename__ = "events"

    __table_args__ = (
        CheckConstraint("ticket_price >= 0"),
        CheckConstraint("total_seats >= 0"),
        CheckConstraint("available_seats >= 0"),
        CheckConstraint("available_seats <= total_seats"),
    )

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True, index=True
    )

    event_code: Mapped[str] = mapped_column(
        String(50), unique=True, index=True, nullable=False
    )

    name: Mapped[str] = mapped_column(
        String(150), nullable=False
    )

    venue: Mapped[str] = mapped_column(
        String(200), nullable=False
    )

    category: Mapped[str] = mapped_column(
        String(50), nullable=False
    )

    event_date: Mapped[datetime] = mapped_column(
        DateTime, nullable=False
    )

    ticket_price: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), nullable=False
    )

    total_seats: Mapped[int] = mapped_column(
        Integer, nullable=False
    )

    available_seats: Mapped[int] = mapped_column(
        Integer, nullable=False
    )

    bookings = relationship(
        "Booking", back_populates="event"
    )
