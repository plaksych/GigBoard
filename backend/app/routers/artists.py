from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.artist import Artist
from app.models.booking import Booking
from app.models.technical_rider import TechnicalRider
from app.schemas.artist import ArtistCreate, ArtistUpdate, ArtistResponse
from app.schemas.technical_rider import TechnicalRiderResponse
from app.auth.dependencies import get_current_user, require_role

router = APIRouter(prefix="/api/artists", tags=["artists"])

@router.get("/", response_model=list[ArtistResponse])
def list_artists(db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    """Возвращает список всех артистов."""
    return db.query(Artist).all()

@router.get("/{artist_id}", response_model=ArtistResponse)
def get_artist(artist_id: int, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    """Возвращает артиста по ID."""
    artist = db.query(Artist).filter(Artist.artist_id == artist_id).first()
    if not artist:
        raise HTTPException(status_code=404, detail="Артист не найден")
    return artist

@router.post("/", response_model=ArtistResponse, status_code=status.HTTP_201_CREATED)
def create_artist(
    data: ArtistCreate,
    db: Session = Depends(get_db),
    current_user = Depends(require_role(["organizer", "manager"]))
):
    """Создает нового артиста."""
    artist = Artist(**data.model_dump())
    db.add(artist)
    db.commit()
    db.refresh(artist)
    return artist

@router.put("/{artist_id}", response_model=ArtistResponse)
def update_artist(
    artist_id: int,
    data: ArtistUpdate,
    db: Session = Depends(get_db),
    current_user = Depends(require_role(["organizer", "manager"]))
):
    """Обновляет информацию об артисте."""
    artist = db.query(Artist).filter(Artist.artist_id == artist_id).first()
    if not artist:
        raise HTTPException(status_code=404, detail="Артист не найден")
        
    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(artist, key, value)
        
    db.commit()
    db.refresh(artist)
    return artist

@router.delete("/{artist_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_artist(
    artist_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(require_role(["organizer", "manager"]))
):
    """Удаляет артиста."""
    artist = db.query(Artist).filter(Artist.artist_id == artist_id).first()
    if not artist:
        raise HTTPException(status_code=404, detail="Артист не найден")
        
    try:
        db.delete(artist)
        db.commit()
    except Exception:
        db.rollback()
        raise HTTPException(status_code=400, detail="Невозможно удалить артиста (есть активные бронирования)")

@router.get("/{artist_id}/rider", response_model=TechnicalRiderResponse)
def get_artist_rider(artist_id: int, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    """Возвращает технический райдер последнего подтвержденного или созданного бронирования артиста."""
    rider = db.query(TechnicalRider).join(Booking).filter(
        Booking.artist_id == artist_id
    ).order_by(Booking.created_at.desc()).first()
    
    if not rider:
        raise HTTPException(status_code=404, detail="Технический райдер не найден для данного артиста")
    return rider
