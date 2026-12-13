
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    Integer, String, DateTime, ForeignKey, Numeric, CheckConstraint
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Booking(Base):
    __tablename__ = "bookings"

    __table_args__ = (
        CheckConstraint("tickets >= 1"),
        CheckConstraint("total_price >= 0"),
    )

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True, index=True
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"), nullable=False
    )

    event_id: Mapped[int] = mapped_column(
        ForeignKey("events.id"), nullable=False
    )

    tickets: Mapped[int] = mapped_column(
        Integer, nullable=False
    )

    ticket_price: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), nullable=False
    )

    total_price: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), nullable=False
    )

    booking_date: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(20), default="CONFIRMED", nullable=False
    )

    user = relationship(
        "User", back_populates="bookings"
    )

    event = relationship(
        "Event", back_populates="bookings"
    )
