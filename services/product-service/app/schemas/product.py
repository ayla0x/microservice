# app/schemas/product.py
# Response schemas for the Product Service.
#
# In the public display section, exactly these fields must be shown:
# id, name, price, stock, category


from pydantic import BaseModel


class ProductPublic(BaseModel):
    # Fields returned in public product responses: id, name, price, stock, category.
    id: int
    name: str
    price: float
    stock: int
    category: str | None = None

    class Config:
        from_attributes = True
