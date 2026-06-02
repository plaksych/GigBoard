from sqlalchemy import Column, Integer, String, Numeric, ForeignKey, DateTime, func
from sqlalchemy.orm import relationship
from app.database import Base

class Ticket(Base):
    __tablename__ = "ticket"

    id_ticket = Column(Integer, primary_key=True, autoincrement=True)
    category = Column(String(100), nullable=False)
    price = Column(Numeric(10, 2), nullable=False)
    status = Column(String(20), nullable=False, default="free")
    buyer_name = Column(String(200))
    buyer_phone = Column(String(30))
    sold_at = Column(DateTime)
    id_event = Column(Integer, ForeignKey("event.id_event", ondelete="CASCADE"), nullable=False)
    created_at = Column(DateTime, server_default=func.now())

    event = relationship("Event", back_populates="tickets")
