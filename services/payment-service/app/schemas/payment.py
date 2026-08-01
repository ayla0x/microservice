# Pydantic schemas for Payment Service.


from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class PaymentPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    order_id: int
    total_price: Decimal
    transaction_time: datetime
    is_successful: bool
    tracking_code: str | None = None
    created_at: datetime
