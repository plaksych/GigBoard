from sqlalchemy import Column, Integer, String, Text, DateTime, func
from sqlalchemy.orm import relationship
from app.database import Base

class Artist(Base):
    __tablename__ = "artist"

    id_artist = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(200), nullable=False)
    genre = Column(String(100))
    contact_name = Column(String(200))
    contact_phone = Column(String(30))
    contact_email = Column(String(150))
    description = Column(Text)
    created_at = Column(DateTime, server_default=func.now())

    bookings = relationship("Booking", back_populates="artist")
