from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import text
from typing import Optional
from app.database import get_db
from app.models.ticket import Ticket
from app.models.event import Event
from app.schemas.ticket import TicketCreate, TicketSell, TicketResponse
from app.auth.dependencies import get_current_user, require_role

router = APIRouter(prefix="/api/tickets", tags=["tickets"])

@router.get("/", response_model=list[TicketResponse])
def list_tickets(
    id_event: Optional[int] = None,
    status: Optional[str] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(10000, le=100000),
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Возвращает список билетов с фильтрацией."""
    query = db.query(Ticket)
    if id_event is not None:
        query = query.filter(Ticket.id_event == id_event)
    if status:
        query = query.filter(Ticket.status == status)
    return query.offset(skip).limit(limit).all()

@router.post("/", response_model=TicketResponse, status_code=status.HTTP_201_CREATED)
def create_ticket(
    data: TicketCreate,
    db: Session = Depends(get_db),
    current_user = Depends(require_role(["organizer", "cashier"]))
):
    """Создает новый свободный билет."""
    event = db.query(Event).filter(Event.id_event == data.id_event).first()
    if not event:
        raise HTTPException(status_code=400, detail="Указанное мероприятие не существует")
        
    ticket = Ticket(**data.model_dump(), status="free")
    db.add(ticket)
    db.commit()
    db.refresh(ticket)
    return ticket

@router.post("/{id_ticket}/sell", response_model=TicketResponse)
def sell_ticket(
    id_ticket: int,
    data: TicketSell,
    db: Session = Depends(get_db),
    current_user = Depends(require_role(["organizer", "cashier"]))
):
    """Оформляет продажу билета через хранимую процедуру sp_sell_ticket."""
    try:
        db.execute(
            text("CALL sp_sell_ticket(:id_ticket, :buyer_name, :buyer_phone)"),
            {
                "id_ticket": id_ticket,
                "buyer_name": data.buyer_name,
                "buyer_phone": data.buyer_phone
            }
        )
        db.commit()
    except Exception as e:
        db.rollback()
        error_msg = str(e).split('\n')[0]
        if "EXCEPTION:" in error_msg:
            clean_msg = error_msg.split("EXCEPTION:")[-1].strip()
            raise HTTPException(status_code=400, detail=clean_msg)
        raise HTTPException(status_code=400, detail=f"Ошибка выполнения процедуры: {error_msg}")
        
    ticket = db.query(Ticket).filter(Ticket.id_ticket == id_ticket).first()
    return ticket

@router.post("/{id_ticket}/refund", response_model=TicketResponse)
def refund_ticket(
    id_ticket: int,
    db: Session = Depends(get_db),
    current_user = Depends(require_role(["organizer", "cashier"]))
):
    """Оформляет возврат билета (триггер в БД автоматически очистит данные покупателя)."""
    ticket = db.query(Ticket).filter(Ticket.id_ticket == id_ticket).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Билет не найден")
        
    if ticket.status != "sold":
        raise HTTPException(status_code=400, detail="Нельзя вернуть непроданный билет")
        
    ticket.status = "refunded"
    db.commit()
    db.refresh(ticket)
    return ticket

@router.get("/event/{id_event}/guests", response_model=list[TicketResponse])
def list_guests(
    id_event: int,
    db: Session = Depends(get_db),
    current_user = Depends(require_role(["organizer", "cashier"]))
):
    """Возвращает список проданных билетов (гостей) на мероприятие."""
    return db.query(Ticket).filter(
        Ticket.id_event == id_event,
        Ticket.status == "sold"
    ).all()
