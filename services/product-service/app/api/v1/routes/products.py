## Product routes.

from fastapi import APIRouter, Depends, Form, HTTPException, status
from sqlalchemy.orm import Session

from app.core.deps import require_admin_token
from app.db.session import get_db
from app.schemas.product import ProductPublic
from app.services.products import (
    list_products,
    get_product_by_id,
    get_product_by_name,
    create_product,
    update_product,
    delete_product,
)

router = APIRouter(prefix="/products", tags=["products"])


# ==================== Public endpoints ====================

@router.get("", response_model=list[ProductPublic])
def public_list_products(db: Session = Depends(get_db)):
    # Publicly list products without requiring login.
    return list_products(db)


@router.get("/{product_id}", response_model=ProductPublic)
def public_get_product_by_id(product_id: int, db: Session = Depends(get_db)):
    # Publicly get product details by id.
    product = get_product_by_id(db, product_id)
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found.",
        )
    return product


@router.get("/by-name/{name}", response_model=ProductPublic)
def public_get_product_by_name(name: str, db: Session = Depends(get_db)):
    # Publicly get product details by name.
    product = get_product_by_name(db, name)
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found.",
        )
    return product


# ==================== Admin endpoints ====================

@router.post("", response_model=ProductPublic)
def admin_create_product(
    _: dict = Depends(require_admin_token),
    db: Session = Depends(get_db),
    name: str = Form(...),
    price: float = Form(...),
    stock: int | None = Form(None),
    category: str | None = Form(None),
):
    # Create a product (admin only).
    if price < 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Price cannot be negative.",
        )
    if stock is not None and stock < 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Stock cannot be negative.",
        )

    return create_product(db, name=name, price=price, stock=stock, category=category)


@router.put("/{product_id}", response_model=ProductPublic)
def admin_update_product(
    product_id: int,
    _: dict = Depends(require_admin_token),
    db: Session = Depends(get_db),
    name: str | None = Form(None),
    price: float | None = Form(None),
    stock: int | None = Form(None),
    category: str | None = Form(None),
):
    # Update a product (admin only).
    product = get_product_by_id(db, product_id)
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found.",
        )

    if price is not None and price < 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Price cannot be negative.",
        )
    if stock is not None and stock < 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Stock cannot be negative.",
        )

    updated = update_product(db, product=product, name=name, price=price, stock=stock, category=category)

    return updated


@router.delete("/{product_id}")
def admin_delete_product(
    product_id: int,
    _: dict = Depends(require_admin_token),
    db: Session = Depends(get_db),
):
    # Delete a product by id (admin only).
    product = get_product_by_id(db, product_id)
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found.",
        )

    delete_product(db, product=product)
    return {"message": "Product deleted successfully."}
