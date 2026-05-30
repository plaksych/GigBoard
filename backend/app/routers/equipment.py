from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import Optional
from app.database import get_db
from app.models.equipment import Equipment
from app.models.venue import Venue
from app.schemas.equipment import EquipmentCreate, EquipmentUpdate, EquipmentResponse
from app.auth.dependencies import get_current_user, require_role

router = APIRouter(prefix="/api/equipment", tags=["equipment"])

@router.get("/", response_model=list[EquipmentResponse])
def list_equipment(
    venue_id: Optional[int] = None,
    type: Optional[str] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Возвращает список оборудования площадок с фильтрацией."""
    query = db.query(Equipment)
    if venue_id is not None:
        query = query.filter(Equipment.venue_id == venue_id)
    if type:
        query = query.filter(Equipment.type == type)
    if status:
        query = query.filter(Equipment.status == status)
    return query.all()

@router.post("/", response_model=EquipmentResponse, status_code=status.HTTP_201_CREATED)
def create_equipment(
    data: EquipmentCreate,
    db: Session = Depends(get_db),
    current_user = Depends(require_role(["organizer", "tech_director"]))
):
    """Добавляет новое оборудование."""
    venue = db.query(Venue).filter(Venue.venue_id == data.venue_id).first()
    if not venue:
        raise HTTPException(status_code=400, detail="Указанная площадка не существует")
        
    equipment = Equipment(**data.model_dump())
    db.add(equipment)
    db.commit()
    db.refresh(equipment)
    return equipment

@router.put("/{equipment_id}", response_model=EquipmentResponse)
def update_equipment(
    equipment_id: int,
    data: EquipmentUpdate,
    db: Session = Depends(get_db),
    current_user = Depends(require_role(["organizer", "tech_director"]))
):
    """Обновляет статус и данные оборудования."""
    equipment = db.query(Equipment).filter(Equipment.equipment_id == equipment_id).first()
    if not equipment:
        raise HTTPException(status_code=404, detail="Оборудование не найдено")
        
    if data.venue_id is not None:
        venue = db.query(Venue).filter(Venue.venue_id == data.venue_id).first()
        if not venue:
            raise HTTPException(status_code=400, detail="Указанная площадка не существует")
            
    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(equipment, key, value)
        
    db.commit()
    db.refresh(equipment)
    return equipment

@router.delete("/{equipment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_equipment(
    equipment_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(require_role(["organizer", "tech_director"]))
):
    """Удаляет оборудование из базы данных."""
    equipment = db.query(Equipment).filter(Equipment.equipment_id == equipment_id).first()
    if not equipment:
        raise HTTPException(status_code=404, detail="Оборудование не найдено")
        
    try:
        db.delete(equipment)
        db.commit()
    except Exception:
        db.rollback()
        raise HTTPException(status_code=400, detail="Невозможно удалить оборудование (используется в райдерах)")
