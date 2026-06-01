from sqlalchemy import Column, Integer, Boolean, Text, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship
from app.database import Base

class RiderEquipment(Base):
    __tablename__ = "rider_equipment"

    id_rider_equipment = Column(Integer, primary_key=True, autoincrement=True)
    quantity = Column(Integer, nullable=False, default=1)
    is_provided = Column(Boolean, nullable=False, default=False)
    notes = Column(Text)
    id_rider = Column(Integer, ForeignKey("technical_rider.id_rider", ondelete="CASCADE"), nullable=False)
    id_equipment = Column(Integer, ForeignKey("equipment.id_equipment", ondelete="RESTRICT"), nullable=False)

    technical_rider = relationship("TechnicalRider", back_populates="rider_equipments")
    equipment = relationship("Equipment", back_populates="rider_equipments")

    __table_args__ = (
        UniqueConstraint("id_rider", "id_equipment", name="id_rider_id_equipment_rider_equipment_key"),
    )
