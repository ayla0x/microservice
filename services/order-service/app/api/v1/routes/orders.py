# User endpoints for orders (Form-based).
# - POST   /orders                         Create an order (with an initial item).
# - GET    /orders                         List user orders (failed orders are hidden).
# - GET    /orders/{order_id}              View a user order (failed => 404).
# - POST   /orders/{order_id}/items        Add a new product to an order.
# - PUT    /orders/{order_id}/items/{pid}  Update quantity of a product in an order.
# - DELETE /orders/{order_id}/items/{pid}  Remove a product from an order.
# - DELETE /orders/{order_id}              Completely delete an order.
# - POST   /orders/{order_id}/checkout     Start payment: refresh prices + reserve stock + total_price.

from fastapi import APIRouter, Depends, Form, HTTPException, status
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import get_db
from app.schemas.order import OrderPublic
from app.services.orders import (
    create_order_with_item,
    list_my_orders,
    get_my_order,
    add_item_to_order,
    update_item_quantity,
    delete_item_from_order,
    delete_order_by_user,
    checkout_order,
)

router = APIRouter(prefix="/orders", tags=["orders"])


@router.post("", response_model=OrderPublic)
def create_order(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
    product_id: int = Form(...),
    quantity: int = Form(...),
):
    try:
        return create_order_with_item(db, current_user, product_id, quantity)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error while creating order: {str(e)}"
        )


@router.get("", response_model=list[OrderPublic])
def my_orders(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    return list_my_orders(db, current_user)


@router.get("/{order_id}", response_model=OrderPublic)
def my_order(
    order_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    order = get_my_order(db, current_user, order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found.")
    return order


@router.post("/{order_id}/items", response_model=OrderPublic)
def add_item(
    order_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
    product_id: int = Form(...),
    quantity: int = Form(...),
):
    try:
        return add_item_to_order(db, current_user, order_id, product_id, quantity)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error while adding product to order: {str(e)}"
        )


@router.put("/{order_id}/items/{product_id}", response_model=OrderPublic)
def update_qty(
    order_id: int,
    product_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
    quantity: int = Form(...),
):
    try:
        return update_item_quantity(db, current_user, order_id, product_id, quantity)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error while updating quantity: {str(e)}"
        )


@router.delete("/{order_id}/items/{product_id}", response_model=OrderPublic)
def delete_item(
    order_id: int,
    product_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    try:
        return delete_item_from_order(db, current_user, order_id, product_id)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error while deleting product from order: {str(e)}"
        )


@router.delete("/{order_id}")
def delete_order(
    order_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    try:
        delete_order_by_user(db, current_user, order_id)
        return {"message": "Order deleted."}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error while deleting order: {str(e)}"
        )


@router.post("/{order_id}/checkout", response_model=OrderPublic)
def checkout(
    order_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    # Start payment: reserve inventory and change status to pending_payment.
    try:
        return checkout_order(db, current_user, order_id)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error during checkout: {str(e)}"
        )
