from sqlalchemy import Column, Integer, Numeric, String, Date, ForeignKey, DateTime, func
from sqlalchemy.orm import relationship
from app.database import Base

class Booking(Base):
    __tablename__ = "booking"

    id_booking = Column(Integer, primary_key=True, autoincrement=True)
    fee = Column(Numeric(12, 2))
    status = Column(String(50), nullable=False, default="negotiation")
    booking_date = Column(Date, nullable=False, server_default=func.current_date())
    notes = Column(String)
    id_event = Column(Integer, ForeignKey("event.id_event", ondelete="CASCADE"), nullable=False)
    id_artist = Column(Integer, ForeignKey("artist.id_artist", ondelete="RESTRICT"), nullable=False)
    created_at = Column(DateTime, server_default=func.now())

    event = relationship("Event", back_populates="bookings")
    artist = relationship("Artist", back_populates="bookings")
    technical_rider = relationship("TechnicalRider", uselist=False, back_populates="booking")
