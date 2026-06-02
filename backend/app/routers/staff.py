from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.staff import Staff
from app.models.staff_assignment import StaffAssignment
from app.models.event import Event
from app.schemas.staff import StaffCreate, StaffUpdate, StaffResponse, StaffAssignmentCreate, StaffAssignmentResponse
from app.auth.dependencies import get_current_user, require_role

router = APIRouter(tags=["staff"])

# ============================================================
# РАЗДЕЛ: Справочник Персонала
# ============================================================

@router.get("/api/staff", response_model=list[StaffResponse])
def list_staff(db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    """Возвращает список всех сотрудников."""
    return db.query(Staff).all()

@router.post("/api/staff", response_model=StaffResponse, status_code=status.HTTP_201_CREATED)
def create_staff(
    data: StaffCreate,
    db: Session = Depends(get_db),
    current_user = Depends(require_role(["organizer", "tech_director"]))
):
    """Добавляет нового сотрудника в штат."""
    staff = Staff(**data.model_dump())
    db.add(staff)
    db.commit()
    db.refresh(staff)
    return staff

@router.put("/api/staff/{id_staff}", response_model=StaffResponse)
def update_staff(
    id_staff: int,
    data: StaffUpdate,
    db: Session = Depends(get_db),
    current_user = Depends(require_role(["organizer", "tech_director"]))
):
    """Обновляет контакты или роль сотрудника."""
    staff = db.query(Staff).filter(Staff.id_staff == id_staff).first()
    if not staff:
        raise HTTPException(status_code=404, detail="Сотрудник не найден")
        
    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(staff, key, value)
        
    db.commit()
    db.refresh(staff)
    return staff

@router.delete("/api/staff/{id_staff}", status_code=status.HTTP_204_NO_CONTENT)
def delete_staff(
    id_staff: int,
    db: Session = Depends(get_db),
    current_user = Depends(require_role(["organizer", "tech_director"]))
):
    """Удаляет сотрудника из штата."""
    staff = db.query(Staff).filter(Staff.id_staff == id_staff).first()
    if not staff:
        raise HTTPException(status_code=404, detail="Сотрудник не найден")
        
    try:
        db.delete(staff)
        db.commit()
    except Exception:
        db.rollback()
        raise HTTPException(status_code=400, detail="Невозможно удалить сотрудника (назначен на мероприятия)")

# ============================================================
# РАЗДЕЛ: Назначения на Мероприятия
# ============================================================

@router.get("/api/events/{id_event}/assignments", response_model=list[StaffAssignmentResponse])
def list_event_assignments(id_event: int, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    """Возвращает список персонала, назначенного на мероприятие."""
    event = db.query(Event).filter(Event.id_event == id_event).first()
    if not event:
        raise HTTPException(status_code=404, detail="Мероприятие не найдено")
    return db.query(StaffAssignment).filter(StaffAssignment.id_event == id_event).all()

@router.post("/api/events/{id_event}/assignments", response_model=StaffAssignmentResponse, status_code=status.HTTP_201_CREATED)
def assign_staff_to_event(
    id_event: int,
    data: StaffAssignmentCreate,
    db: Session = Depends(get_db),
    current_user = Depends(require_role(["organizer", "tech_director"]))
):
    """Назначает сотрудника на мероприятие."""
    if data.id_event != id_event:
        raise HTTPException(status_code=400, detail="ID мероприятия в URL и в теле запроса не совпадают")
        
    # Проверка события и сотрудника
    event = db.query(Event).filter(Event.id_event == id_event).first()
    staff = db.query(Staff).filter(Staff.id_staff == data.id_staff).first()
    if not event or not staff:
        raise HTTPException(status_code=400, detail="Событие или сотрудник не найдены")
        
    # Проверка на дублирование
    existing = db.query(StaffAssignment).filter(
        StaffAssignment.id_event == id_event,
        StaffAssignment.id_staff == data.id_staff
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="Сотрудник уже назначен на это мероприятие")

    assignment = StaffAssignment(**data.model_dump())
    db.add(assignment)
    db.commit()
    db.refresh(assignment)
    return assignment

@router.delete("/api/events/{id_event}/assignments/{id_assignment}", status_code=status.HTTP_204_NO_CONTENT)
def remove_staff_assignment(
    id_event: int,
    id_assignment: int,
    db: Session = Depends(get_db),
    current_user = Depends(require_role(["organizer", "tech_director"]))
):
    """Снимает сотрудника с мероприятия."""
    assignment = db.query(StaffAssignment).filter(
        StaffAssignment.id_assignment == id_assignment,
        StaffAssignment.id_event == id_event
    ).first()
    if not assignment:
        raise HTTPException(status_code=404, detail="Назначение не найдено")
        
    db.delete(assignment)
    db.commit()
