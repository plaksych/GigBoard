from pydantic import BaseModel, ConfigDict
from datetime import datetime
from typing import Optional

class RiderEquipmentBase(BaseModel):
    quantity: int = 1
    is_provided: bool = False
    notes: Optional[str] = None
    equipment_id: int

class RiderEquipmentCreate(RiderEquipmentBase):
    pass

class RiderEquipmentResponse(RiderEquipmentBase):
    id: int
    rider_id: int
    equipment_name: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)

class TechnicalRiderBase(BaseModel):
    requirements: str
    booking_id: int

class TechnicalRiderCreate(TechnicalRiderBase):
    pass

class TechnicalRiderResponse(TechnicalRiderBase):
    rider_id: int
    created_at: datetime
    updated_at: datetime
    rider_equipments: list[RiderEquipmentResponse] = []

    model_config = ConfigDict(from_attributes=True)
