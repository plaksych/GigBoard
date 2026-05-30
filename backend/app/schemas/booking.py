from pydantic import BaseModel, ConfigDict, model_validator
from datetime import date, datetime
from typing import Optional

class BookingBase(BaseModel):
    fee: Optional[float] = None
    notes: Optional[str] = None
    event_id: int
    artist_id: int

class BookingCreate(BookingBase):
    pass

class BookingUpdate(BaseModel):
    fee: Optional[float] = None
    status: Optional[str] = None
    notes: Optional[str] = None
    event_id: Optional[int] = None
    artist_id: Optional[int] = None

class BookingResponse(BookingBase):
    booking_id: int
    status: str
    booking_date: date
    event_title: Optional[str] = None
    artist_name: Optional[str] = None
    artist_phone: Optional[str] = None
    created_at: datetime

    @model_validator(mode="before")
    @classmethod
    def resolve_relations(cls, data):
        if not isinstance(data, dict):
            if hasattr(data, "event") and data.event:
                setattr(data, "event_title", data.event.title)
            if hasattr(data, "artist") and data.artist:
                setattr(data, "artist_name", data.artist.name)
                setattr(data, "artist_phone", data.artist.contact_phone)
        return data

    model_config = ConfigDict(from_attributes=True)
