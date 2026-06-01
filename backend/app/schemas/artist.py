from pydantic import BaseModel, ConfigDict
from datetime import datetime
from typing import Optional

class ArtistBase(BaseModel):
    name: str
    genre: Optional[str] = None
    contact_name: Optional[str] = None
    contact_phone: Optional[str] = None
    contact_email: Optional[str] = None
    description: Optional[str] = None

class ArtistCreate(ArtistBase):
    pass

class ArtistUpdate(BaseModel):
    name: Optional[str] = None
    genre: Optional[str] = None
    contact_name: Optional[str] = None
    contact_phone: Optional[str] = None
    contact_email: Optional[str] = None
    description: Optional[str] = None

class ArtistResponse(ArtistBase):
    id_artist: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
