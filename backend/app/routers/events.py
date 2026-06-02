from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import text
from typing import Optional
from datetime import datetime, date
from app.database import get_db
from app.models.event import Event
from app.models.venue import Venue
from app.schemas.event import EventCreate, EventUpdate, EventResponse
from app.schemas.venue import VenueResponse
from app.auth.dependencies import get_current_user, require_role

router = APIRouter(prefix="/api/events", tags=["events"])

@router.get("/venues", response_model=list[VenueResponse])
def list_venues(db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    """Возвращает список всех площадок."""
    return db.query(Venue).all()

@router.get("/", response_model=list[EventResponse])
def list_events(
    status: Optional[str] = None,
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(10000, le=100000),
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Возвращает список мероприятий с фильтрацией по статусу и диапазону дат."""
    query = db.query(Event)
    if status:
        query = query.filter(Event.status == status)
    if date_from:
        query = query.filter(Event.event_date >= datetime.combine(date_from, datetime.min.time()))
    if date_to:
        query = query.filter(Event.event_date <= datetime.combine(date_to, datetime.max.time()))
    
    return query.offset(skip).limit(limit).all()

@router.get("/{id_event}", response_model=EventResponse)
def get_event(id_event: int, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    """Возвращает мероприятие по ID."""
    event = db.query(Event).filter(Event.id_event == id_event).first()
    if not event:
        raise HTTPException(status_code=404, detail="Мероприятие не найдено")
    return event

@router.post("/", response_model=EventResponse, status_code=status.HTTP_201_CREATED)
def create_event(
    data: EventCreate,
    db: Session = Depends(get_db),
    current_user = Depends(require_role(["organizer", "manager"]))
):
    """Создает новое мероприятие."""
    # Проверка площадки
    venue = db.query(Venue).filter(Venue.id_venue == data.id_venue).first()
    if not venue:
        raise HTTPException(status_code=400, detail="Указанная площадка не существует")
    
    event = Event(**data.model_dump())
    db.add(event)
    db.commit()
    db.refresh(event)
    return event

@router.put("/{id_event}", response_model=EventResponse)
def update_event(
    id_event: int,
    data: EventUpdate,
    db: Session = Depends(get_db),
    current_user = Depends(require_role(["organizer", "manager"]))
):
    """Обновляет мероприятие."""
    event = db.query(Event).filter(Event.id_event == id_event).first()
    if not event:
        raise HTTPException(status_code=404, detail="Мероприятие не найдено")
    
    if data.id_venue is not None:
        venue = db.query(Venue).filter(Venue.id_venue == data.id_venue).first()
        if not venue:
            raise HTTPException(status_code=400, detail="Указанная площадка не существует")
            
    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(event, key, value)
        
    db.commit()
    db.refresh(event)
    return event

@router.delete("/{id_event}", status_code=status.HTTP_204_NO_CONTENT)
def delete_event(
    id_event: int,
    db: Session = Depends(get_db),
    current_user = Depends(require_role(["organizer", "manager"]))
):
    """Удаляет мероприятие."""
    event = db.query(Event).filter(Event.id_event == id_event).first()
    if not event:
        raise HTTPException(status_code=404, detail="Мероприятие не найдено")
    
    try:
        db.delete(event)
        db.commit()
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail="Невозможно удалить мероприятие (связанные сущности)")

@router.post("/{id_event}/complete")
def complete_event(
    id_event: int,
    db: Session = Depends(get_db),
    current_user = Depends(require_role(["organizer"]))
):
    """Закрывает мероприятие с переводом его в статус 'completed' через хранимую процедуру."""
    try:
        result = db.execute(
            text("CALL sp_complete_event(:id_event, NULL, NULL, NULL)"),
            {"id_event": id_event}
        )
        db.commit()
        # Извлекаем результат выполнения
        row = result.fetchone()
        if row:
            revenue, expenses, profit = row
            return {
                "status": "completed",
                "revenue": float(revenue) if revenue is not None else 0.0,
                "expenses": float(expenses) if expenses is not None else 0.0,
                "profit": float(profit) if profit is not None else 0.0
            }
        return {"status": "completed"}
    except Exception as e:
        db.rollback()
        # Отрезаем ошибку PostgreSQL и возвращаем чистое сообщение
        error_msg = str(e).split('\n')[0]
        if "Raise exception" in error_msg or "exception" in error_msg.lower():
            # Если это бизнес-ошибка из RAISE EXCEPTION
            clean_msg = error_msg.split("EXCEPTION:")[-1].strip() if "EXCEPTION:" in error_msg else error_msg
            raise HTTPException(status_code=400, detail=clean_msg)
        raise HTTPException(status_code=400, detail=f"Ошибка выполнения процедуры: {error_msg}")
