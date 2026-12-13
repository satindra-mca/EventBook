from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.event import Event
from app.schemas.event import EventCreate, EventUpdate


def _now_utc_naive() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def create_event(db: Session, event_data: EventCreate) -> Event:
    existing = db.query(Event).filter(Event.event_code == event_data.event_code).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Event code already exists",
        )

    event = Event(**event_data.model_dump())
    db.add(event)
    try:
        db.commit()
        db.refresh(event)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Event code already exists",
        )
    return event


def get_upcoming_events(db: Session) -> list[Event]:
    now = _now_utc_naive()
    return (
        db.query(Event)
        .filter(Event.event_date >= now)
        .order_by(Event.event_date.asc())
        .all()
    )


def search_events(
    db: Session,
    name: Optional[str] = None,
    venue: Optional[str] = None,
    category: Optional[str] = None,
    event_date: Optional[date] = None,
    price: Optional[Decimal] = None,
) -> list[Event]:
    query = db.query(Event)

    if name:
        query = query.filter(Event.name.ilike(f"%{name}%"))
    if venue:
        query = query.filter(Event.venue.ilike(f"%{venue}%"))
    if category:
        query = query.filter(Event.category.ilike(f"%{category}%"))
    if event_date is not None:
        query = query.filter(func.date(Event.event_date) == event_date.isoformat())
    if price is not None:
        query = query.filter(Event.ticket_price <= price)

    return query.order_by(Event.event_date.asc()).all()


def update_event(db: Session, event_id: int, event_data: EventUpdate) -> Event:
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found",
        )

    updates = event_data.model_dump(exclude_unset=True)

    if "event_code" in updates and updates["event_code"] != event.event_code:
        conflict = (
            db.query(Event)
            .filter(Event.event_code == updates["event_code"], Event.id != event_id)
            .first()
        )
        if conflict:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Event code already exists",
            )

    new_total = updates.get("total_seats", event.total_seats)
    new_available = updates.get("available_seats", event.available_seats)
    if new_available > new_total:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="available_seats cannot exceed total_seats",
        )

    for field, value in updates.items():
        setattr(event, field, value)

    try:
        db.commit()
        db.refresh(event)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Event code already exists",
        )
    return event


def delete_event(db: Session, event_id: int) -> None:
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found",
        )
    db.delete(event)
    db.commit()


def add_seats(db: Session, event_id: int, seats: int) -> Event:
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found",
        )
    db.query(Event).filter(Event.id == event_id).update(
        {
            Event.total_seats: Event.total_seats + seats,
            Event.available_seats: Event.available_seats + seats,
        },
        synchronize_session=False,
    )
    db.commit()
    db.refresh(event)
    return event
