from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import text
from typing import Optional
from app.database import get_db
from app.models.booking import Booking
from app.models.event import Event
from app.models.artist import Artist
from app.models.technical_rider import TechnicalRider
from app.schemas.booking import BookingCreate, BookingUpdate, BookingResponse
from app.schemas.technical_rider import TechnicalRiderResponse, TechnicalRiderCreate
from app.auth.dependencies import get_current_user, require_role

router = APIRouter(prefix="/api/bookings", tags=["bookings"])

@router.get("/", response_model=list[BookingResponse])
def list_bookings(
    id_event: Optional[int] = None,
    id_artist: Optional[int] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Возвращает список бронирований с фильтрами."""
    query = db.query(Booking)
    if id_event:
        query = query.filter(Booking.id_event == id_event)
    if id_artist:
        query = query.filter(Booking.id_artist == id_artist)
    if status:
        query = query.filter(Booking.status == status)
    return query.all()

@router.post("/", response_model=BookingResponse, status_code=status.HTTP_201_CREATED)
def create_booking(
    data: BookingCreate,
    db: Session = Depends(get_db),
    current_user = Depends(require_role(["organizer", "manager"]))
):
    """Создает новое бронирование в статусе negotiation."""
    # Проверка существования события и артиста
    event = db.query(Event).filter(Event.id_event == data.id_event).first()
    artist = db.query(Artist).filter(Artist.id_artist == data.id_artist).first()
    if not event or not artist:
        raise HTTPException(status_code=400, detail="Указанное мероприятие или артист не существуют")
        
    # Проверка на дублирование
    existing = db.query(Booking).filter(
        Booking.id_event == data.id_event,
        Booking.id_artist == data.id_artist
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="Бронирование этого артиста на данное мероприятие уже создано")

    booking = Booking(**data.model_dump(), status="negotiation")
    db.add(booking)
    db.commit()
    db.refresh(booking)
    return booking

@router.put("/{id_booking}", response_model=BookingResponse)
def update_booking(
    id_booking: int,
    data: BookingUpdate,
    db: Session = Depends(get_db),
    current_user = Depends(require_role(["organizer", "manager"]))
):
    """Обновляет информацию о бронировании."""
    booking = db.query(Booking).filter(Booking.id_booking == id_booking).first()
    if not booking:
        raise HTTPException(status_code=404, detail="Бронирование не найдено")
        
    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(booking, key, value)
        
    db.commit()
    db.refresh(booking)
    return booking

@router.post("/{id_booking}/confirm", response_model=BookingResponse)
def confirm_booking(
    id_booking: int,
    db: Session = Depends(get_db),
    current_user = Depends(require_role(["organizer", "manager"]))
):
    """Подтверждает бронирование через хранимую процедуру sp_confirm_booking."""
    try:
        db.execute(text("CALL sp_confirm_booking(:id_booking)"), {"id_booking": id_booking})
        db.commit()
    except Exception as e:
        db.rollback()
        error_msg = str(e).split('\n')[0]
        if "EXCEPTION:" in error_msg:
            clean_msg = error_msg.split("EXCEPTION:")[-1].strip()
            raise HTTPException(status_code=400, detail=clean_msg)
        raise HTTPException(status_code=400, detail=f"Ошибка выполнения процедуры: {error_msg}")
        
    booking = db.query(Booking).filter(Booking.id_booking == id_booking).first()
    return booking

@router.post("/{id_booking}/cancel", response_model=BookingResponse)
def cancel_booking(
    id_booking: int,
    db: Session = Depends(get_db),
    current_user = Depends(require_role(["organizer", "manager"]))
):
    """Отменяет бронирование."""
    booking = db.query(Booking).filter(Booking.id_booking == id_booking).first()
    if not booking:
        raise HTTPException(status_code=404, detail="Бронирование не найдено")
        
    booking.status = "cancelled"
    db.commit()
    db.refresh(booking)
    return booking

@router.get("/{id_booking}/rider", response_model=TechnicalRiderResponse)
def get_booking_rider(id_booking: int, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    """Возвращает технический райдер для указанного бронирования."""
    rider = db.query(TechnicalRider).filter(TechnicalRider.id_booking == id_booking).first()
    if not rider:
        raise HTTPException(status_code=404, detail="Технический райдер для этого бронирования не найден")
    return rider

@router.post("/{id_booking}/rider", response_model=TechnicalRiderResponse)
def create_or_update_rider(
    id_booking: int,
    data: TechnicalRiderCreate,
    db: Session = Depends(get_db),
    current_user = Depends(require_role(["organizer", "manager", "tech_director"]))
):
    """Создает или обновляет технический райдер для бронирования."""
    booking = db.query(Booking).filter(Booking.id_booking == id_booking).first()
    if not booking:
        raise HTTPException(status_code=404, detail="Бронирование не найдено")
        
    rider = db.query(TechnicalRider).filter(TechnicalRider.id_booking == id_booking).first()
    if rider:
        rider.requirements = data.requirements
    else:
        rider = TechnicalRider(requirements=data.requirements, id_booking=id_booking)
        db.add(rider)
        
    db.commit()
    db.refresh(rider)
    return rider
