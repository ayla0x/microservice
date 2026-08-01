#Internal API routes for Product Service.
#These endpoints are only accessible via internal API key.


from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field

from app.core.deps_internal import require_internal_token
from app.db.session import get_db
from app.services.inventory import reserve_stock, commit_reservation, release_reservation
from app.services.products import get_product_by_id

router = APIRouter(prefix="/internal", tags=["internal"], include_in_schema=False)


# ==================== Schemas ====================

class ProductInfoResponse(BaseModel):
    id: int
    name: str
    price: float
    stock: int
    category: str | None = None


class ReserveItem(BaseModel):
    product_id: int = Field(..., gt=0)
    quantity: int = Field(..., gt=0)


class ReserveRequest(BaseModel):
    order_id: int = Field(..., gt=0)
    items: list[ReserveItem] = Field(..., min_length=1)


class OrderOnlyRequest(BaseModel):
    order_id: int = Field(..., gt=0)


# ==================== Endpoints ====================

@router.get("/products/{product_id}", response_model=ProductInfoResponse)
def get_product_info(
    product_id: int,
    db: Session = Depends(get_db),
    _: None = Depends(require_internal_token),
):
    # Get product info (price, name, stock) for the Order Service.
    from app.services.inventory import get_available_stock
    
    product = get_product_by_id(db, product_id)
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found.",
        )
    
    # Available stock (stock - reserved).
    available_stock = get_available_stock(db, product_id)
    
    return ProductInfoResponse(
        id=product.id,
        name=product.name,
        price=float(product.price),
        stock=available_stock,
        category=product.category,
    )


@router.post("/inventory/reserve")
def reserve(
    req: ReserveRequest,
    db: Session = Depends(get_db),
    _: None = Depends(require_internal_token),
):
    # Reserve inventory for an order. Reservation is valid for TTL and must be committed or released.
    return reserve_stock(db, req.order_id, [it.model_dump() for it in req.items])


@router.post("/inventory/commit")
def commit(
    req: OrderOnlyRequest,
    db: Session = Depends(get_db),
    _: None = Depends(require_internal_token),
):
    # Commit reservation and decrease stock (after successful payment).
    return commit_reservation(db, req.order_id)


@router.post("/inventory/release")
def release(
    req: OrderOnlyRequest,
    db: Session = Depends(get_db),
    _: None = Depends(require_internal_token),
):
    # Release reservation and restore availability if payment was not completed.
    return release_reservation(db, req.order_id)
