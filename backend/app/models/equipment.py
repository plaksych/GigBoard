from sqlalchemy import Column, Integer, String, Text, ForeignKey, DateTime, func, Numeric
from sqlalchemy.orm import relationship
from app.database import Base

class Equipment(Base):
    __tablename__ = "equipment"

    id_equipment = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(300), nullable=False)
    type = Column(String(100), nullable=False)
    status = Column(String(50), nullable=False, default="available")
    ownership = Column(String(20), nullable=False, default="own")
    cost = Column(Numeric(12, 2), default=0.00)
    description = Column(Text)
    id_venue = Column(Integer, ForeignKey("venue.id_venue", ondelete="RESTRICT"), nullable=False)
    created_at = Column(DateTime, server_default=func.now())

    venue = relationship("Venue", back_populates="equipment")
    rider_equipments = relationship("RiderEquipment", back_populates="equipment")
