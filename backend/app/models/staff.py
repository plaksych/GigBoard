from sqlalchemy import Column, Integer, String, DateTime, func
from sqlalchemy.orm import relationship
from app.database import Base

class Staff(Base):
    __tablename__ = "staff"

    staff_id = Column(Integer, primary_key=True, autoincrement=True)
    full_name = Column(String(300), nullable=False)
    role = Column(String(100), nullable=False)
    phone = Column(String(30))
    email = Column(String(150))
    created_at = Column(DateTime, server_default=func.now())

    assignments = relationship("StaffAssignment", back_populates="staff")
