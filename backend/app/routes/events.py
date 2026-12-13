from datetime import date
from decimal import Decimal
from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import require_admin
from app.database import get_db
from app.models.user import User
from app.schemas.event import AddSeatsRequest, EventCreate, EventResponse, EventUpdate
from app.services import event_service

router = APIRouter(prefix="/api/events", tags=["Events"])


@router.post(
    "",
    response_model=EventResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_event(
    request: EventCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    return event_service.create_event(db, request)


@router.get("", response_model=list[EventResponse])
def get_upcoming_events(db: Session = Depends(get_db)):
    return event_service.get_upcoming_events(db)


@router.get("/search", response_model=list[EventResponse])
def search_events(
    name: Optional[str] = Query(default=None),
    venue: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    date: Optional[date] = Query(default=None),
    price: Optional[Decimal] = Query(default=None, ge=0),
    db: Session = Depends(get_db),
):
    return event_service.search_events(
        db=db,
        name=name,
        venue=venue,
        category=category,
        event_date=date,
        price=price,
    )


@router.put("/{event_id}", response_model=EventResponse)
def update_event(
    event_id: int,
    request: EventUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    return event_service.update_event(db, event_id, request)


@router.delete("/{event_id}", status_code=status.HTTP_200_OK)
def delete_event(
    event_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    event_service.delete_event(db, event_id)
    return {"message": "Event deleted successfully"}


@router.post("/{event_id}/add-seats", response_model=EventResponse)
def add_seats(
    event_id: int,
    request: AddSeatsRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    return event_service.add_seats(db, event_id, request.seats)
