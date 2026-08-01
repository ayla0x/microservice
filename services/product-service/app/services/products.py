# app/services/products.py
# Service layer for product operations:
#
# - List products (public)
# - Get product by id (public)
# - Get product by name (public)
# - Create product (admin only)
# - Update product (admin only)
# - Delete product by id (admin only)

from sqlalchemy.orm import Session
from app.models.product import Product


def list_products(db: Session) -> list[Product]:
    # List products (public).
    return db.query(Product).order_by(Product.id.asc()).all()


def get_product_by_id(db: Session, product_id: int) -> Product | None:
    # Get a product by its id (public).
    return db.query(Product).filter(Product.id == product_id).first()


def get_product_by_name(db: Session, name: str) -> Product | None:
    # Get a product by its name (public).
    return db.query(Product).filter(Product.name == name).first()


def create_product(
    db: Session,
    *,
    name: str,
    price: float,
    stock: int | None = None,
    category: str | None = None,
) -> Product:
    # Create a product:
    # - name and price are required.
    # - stock defaults to 0 if not provided.
    # - category is optional.
    product = Product(
        name=name,
        price=price,
        stock=0 if stock is None else stock,
        category=category,
    )
    db.add(product)
    db.commit()
    db.refresh(product)
    return product


def update_product(
    db: Session,
    *,
    product: Product,
    name: str | None = None,
    price: float | None = None,
    stock: int | None = None,
    category: str | None = None,
) -> Product:
    # Update a product:
    # - All fields are optional and only updated if provided.
    if name is not None:
        product.name = name
    if price is not None:
        product.price = price
    if stock is not None:
        product.stock = stock
    if category is not None:
        product.category = category

    db.add(product)
    db.commit()
    db.refresh(product)
    return product


def delete_product(db: Session, *, product: Product) -> None:
    # Delete a product.
    db.delete(product)
    db.commit()
