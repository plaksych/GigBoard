from sqlalchemy import Column, Integer, String, Text, DateTime, func
from sqlalchemy.orm import relationship
from app.database import Base

class Venue(Base):
    __tablename__ = "venue"

    id_venue = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(200), nullable=False)
    address = Column(String(500), nullable=False)
    capacity = Column(Integer, nullable=False)
    description = Column(Text)
    phone = Column(String(30))
    email = Column(String(150))
    created_at = Column(DateTime, server_default=func.now())

    events = relationship("Event", back_populates="venue")
    equipment = relationship("Equipment", back_populates="venue")
