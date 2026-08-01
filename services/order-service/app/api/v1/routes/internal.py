"""
Internal API routes for Order Service.
These endpoints are only accessible from Payment Service and Product Service.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel

from app.core.deps_internal import require_internal_token
from app.db.session import get_db
from app.schemas.order import OrderPublic
from app.services.orders import mark_payment_succeeded, mark_payment_failed, revert_to_pending

router = APIRouter(prefix="/internal", tags=["internal"] , include_in_schema=False)


class PaymentResultRequest(BaseModel):
    order_id: int
    payment_reference: str | None = None


@router.get("/orders/{order_id}")
def get_order_internal(
    order_id: int,
    db: Session = Depends(get_db),
    _: None = Depends(require_internal_token),
):
    # Fetch order details (for the Payment Service).

    from app.models.order import Order
    
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="The order was not found.")
    
    return {
        "id": order.id,
        "user_id": order.user_id,
        "order_status": order.order_status,
        "payment_status": order.payment_status,
        "total_price": float(order.total_price),
        "items": [
            {
                "product_id": item.product_id,
                "product_name": item.product_name,
                "quantity": item.quantity,
                "unit_price": float(item.unit_price),
            }
            for item in order.items
        ],
    }


@router.post("/orders/{order_id}/payment-succeeded", response_model=OrderPublic)
def payment_succeeded(
    order_id: int,
    db: Session = Depends(get_db),
    _: None = Depends(require_internal_token),
):
    # Report successful payment (from the Payment Service).

    order = mark_payment_succeeded(db, order_id)
    if not order:
        raise HTTPException(status_code=404, detail="The order was not found.")
    
    return order


@router.post("/orders/{order_id}/payment-failed", response_model=OrderPublic)
def payment_failed(
    order_id: int,
    db: Session = Depends(get_db),
    _: None = Depends(require_internal_token),
):
    # Report payment failure (from the Payment Service).

    order = mark_payment_failed(db, order_id)
    if not order:
        raise HTTPException(status_code=404, detail="The order was not found.")
    
    return order


@router.post("/orders/{order_id}/reservation-expired", response_model=OrderPublic)
def reservation_expired(
    order_id: int,
    db: Session = Depends(get_db),
    _: None = Depends(require_internal_token),
):
    # Notify reservation expiration (from the Product Service).
    # The order status changes from pending_payment back to pending.
    
    order = revert_to_pending(db, order_id)
    if not order:
        raise HTTPException(status_code=404, detail="The order was not found.")
    
    return order
