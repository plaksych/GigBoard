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
    event_id: Optional[int] = None,
    status: Optional[str] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(10000, le=100000),
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Возвращает список билетов с фильтрацией."""
    query = db.query(Ticket)
    if event_id is not None:
        query = query.filter(Ticket.event_id == event_id)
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
    event = db.query(Event).filter(Event.event_id == data.event_id).first()
    if not event:
        raise HTTPException(status_code=400, detail="Указанное мероприятие не существует")
        
    ticket = Ticket(**data.model_dump(), status="free")
    db.add(ticket)
    db.commit()
    db.refresh(ticket)
    return ticket

@router.post("/{ticket_id}/sell", response_model=TicketResponse)
def sell_ticket(
    ticket_id: int,
    data: TicketSell,
    db: Session = Depends(get_db),
    current_user = Depends(require_role(["organizer", "cashier"]))
):
    """Оформляет продажу билета через хранимую процедуру sp_sell_ticket."""
    try:
        db.execute(
            text("CALL sp_sell_ticket(:ticket_id, :buyer_name, :buyer_phone)"),
            {
                "ticket_id": ticket_id,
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
        
    ticket = db.query(Ticket).filter(Ticket.ticket_id == ticket_id).first()
    return ticket

@router.post("/{ticket_id}/refund", response_model=TicketResponse)
def refund_ticket(
    ticket_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(require_role(["organizer", "cashier"]))
):
    """Оформляет возврат билета (триггер в БД автоматически очистит данные покупателя)."""
    ticket = db.query(Ticket).filter(Ticket.ticket_id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Билет не найден")
        
    if ticket.status != "sold":
        raise HTTPException(status_code=400, detail="Нельзя вернуть непроданный билет")
        
    ticket.status = "refunded"
    db.commit()
    db.refresh(ticket)
    return ticket

@router.get("/event/{event_id}/guests", response_model=list[TicketResponse])
def list_guests(
    event_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(require_role(["organizer", "cashier"]))
):
    """Возвращает список проданных билетов (гостей) на мероприятие."""
    return db.query(Ticket).filter(
        Ticket.event_id == event_id,
        Ticket.status == "sold"
    ).all()
