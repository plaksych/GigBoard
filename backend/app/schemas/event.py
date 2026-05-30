from pydantic import BaseModel, ConfigDict, model_validator
from datetime import datetime
from typing import Optional

class EventBase(BaseModel):
    title: str
    event_date: datetime
    event_type: str
    budget: Optional[float] = None
    description: Optional[str] = None
    venue_id: int

class EventCreate(EventBase):
    pass

class EventUpdate(BaseModel):
    title: Optional[str] = None
    event_date: Optional[datetime] = None
    event_type: Optional[str] = None
    budget: Optional[float] = None
    description: Optional[str] = None
    venue_id: Optional[int] = None
    status: Optional[str] = None

class EventResponse(EventBase):
    event_id: int
    status: str
    venue_name: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    @model_validator(mode="before")
    @classmethod
    def resolve_relations(cls, data):
        # Если это объект ORM
        if not isinstance(data, dict):
            if hasattr(data, "venue") and data.venue:
                setattr(data, "venue_name", data.venue.name)
        else:
            if "venue" in data and data["venue"]:
                data["venue_name"] = data["venue"].get("name") if isinstance(data["venue"], dict) else data["venue"].name
        return data

    model_config = ConfigDict(from_attributes=True)
