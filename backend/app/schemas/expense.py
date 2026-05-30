from pydantic import BaseModel, ConfigDict, model_validator
from datetime import date, datetime
from typing import Optional

class ExpenseBase(BaseModel):
    category: str
    amount: float
    description: Optional[str] = None
    expense_date: date
    event_id: int

class ExpenseCreate(ExpenseBase):
    pass

class ExpenseUpdate(BaseModel):
    category: Optional[str] = None
    amount: Optional[float] = None
    description: Optional[str] = None
    expense_date: Optional[date] = None
    event_id: Optional[int] = None

class ExpenseResponse(ExpenseBase):
    expense_id: int
    event_title: Optional[str] = None
    created_at: datetime

    @model_validator(mode="before")
    @classmethod
    def resolve_relations(cls, data):
        if not isinstance(data, dict):
            if hasattr(data, "event") and data.event:
                setattr(data, "event_title", data.event.title)
        return data

    model_config = ConfigDict(from_attributes=True)
