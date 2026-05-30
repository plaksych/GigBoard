from pydantic import BaseModel, ConfigDict, model_validator
from datetime import datetime
from typing import Optional

class StaffBase(BaseModel):
    full_name: str
    role: str
    phone: Optional[str] = None
    email: Optional[str] = None
    rate: Optional[float] = 0.0

class StaffCreate(StaffBase):
    pass

class StaffUpdate(BaseModel):
    full_name: Optional[str] = None
    role: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    rate: Optional[float] = None

class StaffResponse(StaffBase):
    staff_id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class StaffAssignmentBase(BaseModel):
    role_at_event: str
    rate: Optional[float] = None
    event_id: int
    staff_id: int

class StaffAssignmentCreate(StaffAssignmentBase):
    pass

class StaffAssignmentResponse(StaffAssignmentBase):
    assignment_id: int
    staff_name: Optional[str] = None
    event_title: Optional[str] = None
    created_at: datetime

    @model_validator(mode="before")
    @classmethod
    def resolve_relations(cls, data):
        if not isinstance(data, dict):
            if hasattr(data, "staff") and data.staff:
                setattr(data, "staff_name", data.staff.full_name)
            if hasattr(data, "event") and data.event:
                setattr(data, "event_title", data.event.title)
        return data

    model_config = ConfigDict(from_attributes=True)
