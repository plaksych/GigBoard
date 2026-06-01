from sqlalchemy import Column, Integer, String, Numeric, ForeignKey, DateTime, func, UniqueConstraint
from sqlalchemy.orm import relationship
from app.database import Base

class StaffAssignment(Base):
    __tablename__ = "staff_assignment"

    id_assignment = Column(Integer, primary_key=True, autoincrement=True)
    role_at_event = Column(String(100), nullable=False)
    rate = Column(Numeric(10, 2))
    id_event = Column(Integer, ForeignKey("event.id_event", ondelete="CASCADE"), nullable=False)
    id_staff = Column(Integer, ForeignKey("staff.id_staff", ondelete="RESTRICT"), nullable=False)
    created_at = Column(DateTime, server_default=func.now())

    event = relationship("Event", back_populates="staff_assignments")
    staff = relationship("Staff", back_populates="assignments")

    __table_args__ = (
        UniqueConstraint("id_event", "id_staff", name="id_staff_id_assignment_event_staff_key"),
    )
