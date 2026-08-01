# app/models/product.py
# Product model according to the requirements:
# Columns:
# - id
# - name
# - price
# - stock (default 0)
# - category

from sqlalchemy import Column, Integer, String, Numeric
from app.db.base import Base


class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)

    # Product name (set unique=True to enforce uniqueness if desired).
    name = Column(String(200), nullable=False, index=True, unique=True)

    # Store price as Numeric to avoid precision loss.
    price = Column(Numeric(12, 2), nullable=False)

    # Stock should default to 0.
    stock = Column(Integer, nullable=False, default=0)

    category = Column(String(120), nullable=True)
