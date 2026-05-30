from sqlalchemy import Column, Integer, Boolean, Text, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship
from app.database import Base

class RiderEquipment(Base):
    __tablename__ = "rider_equipment"

    id = Column(Integer, primary_key=True, autoincrement=True)
    quantity = Column(Integer, nullable=False, default=1)
    is_provided = Column(Boolean, nullable=False, default=False)
    notes = Column(Text)
    rider_id = Column(Integer, ForeignKey("technical_rider.rider_id", ondelete="CASCADE"), nullable=False)
    equipment_id = Column(Integer, ForeignKey("equipment.equipment_id", ondelete="RESTRICT"), nullable=False)

    technical_rider = relationship("TechnicalRider", back_populates="rider_equipments")
    equipment = relationship("Equipment", back_populates="rider_equipments")

    __table_args__ = (
        UniqueConstraint("rider_id", "equipment_id", name="rider_equipment_rider_id_equipment_id_key"),
    )
