from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.event import EventResponse


class BookingCreate(BaseModel):
    tickets: int = Field(..., ge=1)


class BookingResponse(BaseModel):
    id: int
    user_id: int
    event_id: int
    tickets: int
    ticket_price: Decimal
    total_price: Decimal
    booking_date: datetime
    status: str

    model_config = ConfigDict(from_attributes=True)


class BookingWithEventResponse(BookingResponse):
    event: EventResponse
