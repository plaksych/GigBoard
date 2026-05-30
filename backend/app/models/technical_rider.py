from sqlalchemy import Column, Integer, Text, ForeignKey, DateTime, func
from sqlalchemy.orm import relationship
from app.database import Base

class TechnicalRider(Base):
    __tablename__ = "technical_rider"

    rider_id = Column(Integer, primary_key=True, autoincrement=True)
    requirements = Column(Text, nullable=False)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    booking_id = Column(Integer, ForeignKey("booking.booking_id", ondelete="CASCADE"), nullable=False, unique=True)

    booking = relationship("Booking", back_populates="technical_rider")
    rider_equipments = relationship("RiderEquipment", back_populates="technical_rider")
