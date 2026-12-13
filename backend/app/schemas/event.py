from datetime import datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator


class EventCreate(BaseModel):
    event_code: str = Field(..., min_length=1, max_length=50)
    name: str = Field(..., min_length=1, max_length=150)
    venue: str = Field(..., min_length=1, max_length=200)
    category: str = Field(..., min_length=1, max_length=50)
    event_date: datetime
    ticket_price: Decimal = Field(..., ge=0)
    total_seats: int = Field(..., ge=0)
    available_seats: Optional[int] = Field(default=None, ge=0)

    @model_validator(mode="after")
    def validate_seats(self) -> "EventCreate":
        if self.available_seats is None:
            self.available_seats = self.total_seats
        elif self.available_seats > self.total_seats:
            raise ValueError("available_seats cannot exceed total_seats")
        return self


class EventUpdate(BaseModel):
    event_code: Optional[str] = Field(default=None, min_length=1, max_length=50)
    name: Optional[str] = Field(default=None, min_length=1, max_length=150)
    venue: Optional[str] = Field(default=None, min_length=1, max_length=200)
    category: Optional[str] = Field(default=None, min_length=1, max_length=50)
    event_date: Optional[datetime] = None
    ticket_price: Optional[Decimal] = Field(default=None, ge=0)
    total_seats: Optional[int] = Field(default=None, ge=0)
    available_seats: Optional[int] = Field(default=None, ge=0)


class AddSeatsRequest(BaseModel):
    seats: int = Field(..., ge=1)


class EventResponse(BaseModel):
    id: int
    event_code: str
    name: str
    venue: str
    category: str
    event_date: datetime
    ticket_price: Decimal
    total_seats: int
    available_seats: int

    model_config = ConfigDict(from_attributes=True)
