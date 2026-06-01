from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import Optional
from app.database import get_db
from app.models.expense import Expense
from app.models.event import Event
from app.schemas.expense import ExpenseCreate, ExpenseUpdate, ExpenseResponse
from app.auth.dependencies import get_current_user, require_role

router = APIRouter(prefix="/api/expenses", tags=["expenses"])

@router.get("/", response_model=list[ExpenseResponse])
def list_expenses(
    id_event: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Возвращает список расходов с фильтрацией по мероприятию."""
    query = db.query(Expense)
    if id_event is not None:
        query = query.filter(Expense.id_event == id_event)
    return query.all()

@router.post("/", response_model=ExpenseResponse, status_code=status.HTTP_201_CREATED)
def create_expense(
    data: ExpenseCreate,
    db: Session = Depends(get_db),
    current_user = Depends(require_role(["organizer"]))
):
    """Создает расходную статью по мероприятию."""
    event = db.query(Event).filter(Event.id_event == data.id_event).first()
    if not event:
        raise HTTPException(status_code=400, detail="Указанное мероприятие не существует")
        
    expense = Expense(**data.model_dump())
    db.add(expense)
    db.commit()
    db.refresh(expense)
    return expense

@router.put("/{id_expense}", response_model=ExpenseResponse)
def update_expense(
    id_expense: int,
    data: ExpenseUpdate,
    db: Session = Depends(get_db),
    current_user = Depends(require_role(["organizer"]))
):
    """Обновляет информацию по расходу."""
    expense = db.query(Expense).filter(Expense.id_expense == id_expense).first()
    if not expense:
        raise HTTPException(status_code=404, detail="Расходная статья не найдена")
        
    if data.id_event is not None:
        event = db.query(Event).filter(Event.id_event == data.id_event).first()
        if not event:
            raise HTTPException(status_code=400, detail="Указанное мероприятие не существует")
            
    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(expense, key, value)
        
    db.commit()
    db.refresh(expense)
    return expense

@router.delete("/{id_expense}", status_code=status.HTTP_204_NO_CONTENT)
def delete_expense(
    id_expense: int,
    db: Session = Depends(get_db),
    current_user = Depends(require_role(["organizer"]))
):
    """Удаляет расходную статью."""
    expense = db.query(Expense).filter(Expense.id_expense == id_expense).first()
    if not expense:
        raise HTTPException(status_code=404, detail="Расходная статья не найдена")
        
    db.delete(expense)
    db.commit()
