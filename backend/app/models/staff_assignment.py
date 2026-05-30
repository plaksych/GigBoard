from sqlalchemy import Column, Integer, String, Numeric, ForeignKey, DateTime, func, UniqueConstraint
from sqlalchemy.orm import relationship
from app.database import Base

class StaffAssignment(Base):
    __tablename__ = "staff_assignment"

    assignment_id = Column(Integer, primary_key=True, autoincrement=True)
    role_at_event = Column(String(100), nullable=False)
    rate = Column(Numeric(10, 2))
    event_id = Column(Integer, ForeignKey("event.event_id", ondelete="CASCADE"), nullable=False)
    staff_id = Column(Integer, ForeignKey("staff.staff_id", ondelete="RESTRICT"), nullable=False)
    created_at = Column(DateTime, server_default=func.now())

    event = relationship("Event", back_populates="staff_assignments")
    staff = relationship("Staff", back_populates="assignments")

    __table_args__ = (
        UniqueConstraint("event_id", "staff_id", name="staff_assignment_event_id_staff_id_key"),
    )
