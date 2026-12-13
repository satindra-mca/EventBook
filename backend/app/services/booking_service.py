from datetime import datetime, timezone
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.models.booking import Booking
from app.models.event import Event


def _now_utc_naive() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def book_tickets(db: Session, user_id: int, event_id: int, tickets: int) -> Booking:
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found",
        )

    if event.event_date < _now_utc_naive():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot book tickets for a past event",
        )

    updated = (
        db.query(Event)
        .filter(Event.id == event_id, Event.available_seats >= tickets)
        .update(
            {Event.available_seats: Event.available_seats - tickets},
            synchronize_session=False,
        )
    )
    if updated == 0:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Insufficient available seats",
        )

    ticket_price = Decimal(str(event.ticket_price)).quantize(Decimal("0.01"))
    total_price = (ticket_price * tickets).quantize(Decimal("0.01"))

    booking = Booking(
        user_id=user_id,
        event_id=event_id,
        tickets=tickets,
        ticket_price=ticket_price,
        total_price=total_price,
        booking_date=_now_utc_naive(),
        status="CONFIRMED",
    )
    db.add(booking)
    try:
        db.commit()
        db.refresh(booking)
    except Exception:
        db.rollback()
        raise
    return booking


def get_my_bookings(db: Session, user_id: int) -> list[Booking]:
    return (
        db.query(Booking)
        .options(joinedload(Booking.event))
        .filter(Booking.user_id == user_id)
        .order_by(Booking.booking_date.desc())
        .all()
    )


def cancel_booking(db: Session, user_id: int, booking_id: int) -> Booking:
    booking = (
        db.query(Booking)
        .options(joinedload(Booking.event))
        .filter(Booking.id == booking_id)
        .first()
    )
    if not booking:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Booking not found",
        )

    if booking.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to cancel this booking",
        )

    if booking.event.event_date <= _now_utc_naive():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot cancel booking after event has started",
        )

    updated_booking = (
        db.query(Booking)
        .filter(Booking.id == booking_id, Booking.status == "CONFIRMED")
        .update({Booking.status: "CANCELLED"}, synchronize_session=False)
    )
    if updated_booking == 0:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Booking is already cancelled",
        )

    db.query(Event).filter(Event.id == booking.event_id).update(
        {Event.available_seats: Event.available_seats + booking.tickets},
        synchronize_session=False,
    )

    try:
        db.commit()
        db.refresh(booking)
    except Exception:
        db.rollback()
        raise
    return booking
