from pydantic import BaseModel, ConfigDict, model_validator
from datetime import datetime
from typing import Optional

class EquipmentBase(BaseModel):
    name: str
    type: str
    status: Optional[str] = "available"
    ownership: Optional[str] = "own"
    cost: Optional[float] = 0.0
    description: Optional[str] = None
    id_venue: int

class EquipmentCreate(EquipmentBase):
    pass

class EquipmentUpdate(BaseModel):
    name: Optional[str] = None
    type: Optional[str] = None
    status: Optional[str] = None
    ownership: Optional[str] = None
    cost: Optional[float] = None
    description: Optional[str] = None
    id_venue: Optional[int] = None

class EquipmentResponse(EquipmentBase):
    id_equipment: int
    venue_name: Optional[str] = None
    created_at: datetime

    @model_validator(mode="before")
    @classmethod
    def resolve_relations(cls, data):
        if not isinstance(data, dict):
            if hasattr(data, "venue") and data.venue:
                setattr(data, "venue_name", data.venue.name)
        return data

    model_config = ConfigDict(from_attributes=True)
