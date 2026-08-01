# Pydantic schemas for Order Service responses.


from __future__ import annotations

from decimal import Decimal
from typing import List, Literal, Optional

from pydantic import BaseModel, ConfigDict


class OrderItemPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    product_id: int
    product_name: Optional[str] = None
    product_category: Optional[str] = None
    unit_price: Decimal
    quantity: int


class OrderPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int

    full_name: Optional[str] = None
    phone_number: Optional[str] = None
    address: Optional[str] = None
    postal_code: Optional[str] = None

    payment_status: bool
    order_status: Literal[
    "pending",
    "pending_payment", 
    "confirmed",
    "failed",
    "processing",
]


    total_price: Decimal

    items: List[OrderItemPublic]
