from pydantic import BaseModel, Field


class ReserveItem(BaseModel):
    product_id: int
    quantity: int = Field(gt=0)


class ReserveRequest(BaseModel):
    order_id: int
    items: list[ReserveItem]


class OrderOnlyRequest(BaseModel):
    order_id: int
