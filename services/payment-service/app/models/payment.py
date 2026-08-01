# Payment transaction model.

from datetime import datetime
from decimal import Decimal

from sqlalchemy import Boolean, Column, DateTime, Integer, Numeric, String

from app.db.base import Base


class Payment(Base):
    __tablename__ = "payments"

    id = Column(Integer, primary_key=True, index=True)
    
    # Order identifier
    order_id = Column(Integer, nullable=False, index=True)
    
    # Payment amount
    total_price = Column(Numeric(18, 2), nullable=False)
    
    # Transaction time
    transaction_time = Column(DateTime, nullable=False, default=datetime.utcnow)
    
    # Successful or not
    is_successful = Column(Boolean, nullable=False, default=False)
    
    # Tracking code (Stripe session_id)
    tracking_code = Column(String(255), nullable=True, index=True)
        
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
