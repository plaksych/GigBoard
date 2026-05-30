from sqlalchemy import Column, Integer, Numeric, String, Date, ForeignKey, DateTime, func
from sqlalchemy.orm import relationship
from app.database import Base

class Booking(Base):
    __tablename__ = "booking"

    booking_id = Column(Integer, primary_key=True, autoincrement=True)
    fee = Column(Numeric(12, 2))
    status = Column(String(50), nullable=False, default="negotiation")
    booking_date = Column(Date, nullable=False, server_default=func.current_date())
    notes = Column(String)
    event_id = Column(Integer, ForeignKey("event.event_id", ondelete="CASCADE"), nullable=False)
    artist_id = Column(Integer, ForeignKey("artist.artist_id", ondelete="RESTRICT"), nullable=False)
    created_at = Column(DateTime, server_default=func.now())

    event = relationship("Event", back_populates="bookings")
    artist = relationship("Artist", back_populates="bookings")
    technical_rider = relationship("TechnicalRider", uselist=False, back_populates="booking")
