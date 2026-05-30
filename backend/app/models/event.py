from sqlalchemy import Column, Integer, String, Text, DateTime, Numeric, ForeignKey, func
from sqlalchemy.orm import relationship
from app.database import Base

class Event(Base):
    __tablename__ = "event"

    event_id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String(300), nullable=False)
    event_date = Column(DateTime, nullable=False)
    event_type = Column(String(100), nullable=False)
    status = Column(String(50), nullable=False, default="draft")
    budget = Column(Numeric(12, 2))
    description = Column(Text)
    venue_id = Column(Integer, ForeignKey("venue.venue_id", ondelete="RESTRICT"), nullable=False)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    venue = relationship("Venue", back_populates="events")
    bookings = relationship("Booking", back_populates="event")
    tickets = relationship("Ticket", back_populates="event")
    expenses = relationship("Expense", back_populates="event")
    staff_assignments = relationship("StaffAssignment", back_populates="event")
