from pydantic import BaseModel, ConfigDict
from datetime import datetime
from typing import Optional

class VenueBase(BaseModel):
    name: str
    address: str
    capacity: int
    description: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None

class VenueCreate(VenueBase):
    pass

class VenueUpdate(BaseModel):
    name: Optional[str] = None
    address: Optional[str] = None
    capacity: Optional[int] = None
    description: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None

class VenueResponse(VenueBase):
    id_venue: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
