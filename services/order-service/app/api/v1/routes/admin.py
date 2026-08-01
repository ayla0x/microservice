# Admin endpoints for orders (admin only).
# 8) View all orders.
# 9) View order by order_id.
# 10) View orders for a given user_id.
# 11) Permanently delete an order by order_id.
# 12) View the payment status of an order.

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.deps import get_current_admin
from app.db.session import get_db
from app.schemas.order import OrderPublic
from app.services.orders import (
    # admin_delete_order,
    admin_get_order,
    admin_list_orders,
    admin_list_orders_by_user,
)

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/orders", response_model=list[OrderPublic])
def all_orders(
    db: Session = Depends(get_db),
    _: dict = Depends(get_current_admin),
):
    return admin_list_orders(db)


@router.get("/orders/{order_id}", response_model=OrderPublic)
def get_order(
    order_id: int,
    db: Session = Depends(get_db),
    _: dict = Depends(get_current_admin),
):
    order = admin_get_order(db, order_id=order_id)
    if not order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found.")
    return order


@router.get("/users/{user_id}/orders", response_model=list[OrderPublic])
def orders_by_user(
    user_id: int,
    db: Session = Depends(get_db),
    _: dict = Depends(get_current_admin),
):
    return admin_list_orders_by_user(db, user_id=user_id)


@router.delete("/orders/{order_id}")
def delete_order(
    order_id: int,
    db: Session = Depends(get_db),
    _: dict = Depends(get_current_admin),
):
    order = admin_get_order(db, order_id=order_id)
    if not order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found.")

    admin_delete_order(db, order=order)
    return {"message": "Order was deleted by admin."}


@router.get("/orders/{order_id}/payment-status")
def payment_status(
    order_id: int,
    db: Session = Depends(get_db),
    _: dict = Depends(get_current_admin),
):
    order = admin_get_order(db, order_id=order_id)
    if not order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found.")
    return {"order_id": order.id, "payment_status": order.payment_status}
