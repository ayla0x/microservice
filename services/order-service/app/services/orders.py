# Business logic for Order Service.


from decimal import Decimal
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.models.order import Order, OrderItem
from app.services.external import (
    fetch_user_profile_required,
    fetch_product_info,
    reserve_inventory,
    release_inventory,
    commit_inventory,
)
from app.messaging.rabbitmq import publish_event


def _recalc_total(order: Order) -> Decimal:
    # Calculate the total price of an order.
    total = Decimal("0.00")
    for item in order.items:
        total += (item.unit_price or Decimal("0.00")) * int(item.quantity)
    return total.quantize(Decimal("0.01"))


def _has_open_order(db: Session, user_id: int) -> Order | None:
    # Check if the user has an open order.
    return (
        db.query(Order)
        .filter(
            Order.user_id == user_id,
            Order.order_status.in_(["pending", "pending_payment", "confirmed"])
        )
        .first()
    )


# ==================== User Operations ====================

def create_order_with_item(
    db: Session,
    current_user: dict,
    product_id: int,
    quantity: int,
) -> Order:
    # Create a new order with one product.
    if quantity <= 0:
        raise ValueError("Quantity must be greater than zero.")
    
    user_profile = fetch_user_profile_required(current_user["access_token"])
    
    open_order = _has_open_order(db, user_profile["id"])
    if open_order:
        raise ValueError(
            f"You have an open order (ID {open_order.id}). "
            "Please resolve it first."
        )
    
    product = fetch_product_info(product_id)
    
    available_stock = product.get("stock", 0)
    if available_stock < quantity:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Insufficient stock. Available: {available_stock}"
        )
    
    order = Order(
        user_id=user_profile["id"],
        full_name=user_profile.get("full_name"),
        phone_number=user_profile.get("phone_number"),
        address=user_profile.get("address"),
        postal_code=user_profile.get("postal_code"),
        payment_status=False,
        order_status="pending",
        total_price=Decimal("0.00"),
    )
    
    item = OrderItem(
        product_id=product_id,
        product_name=product.get("name"),
        product_category=product.get("category"),
        unit_price=Decimal(str(product.get("price", 0))),
        quantity=quantity,
    )
    
    order.items.append(item)
    order.total_price = _recalc_total(order)
    
    db.add(order)
    db.commit()
    db.refresh(order)
    
    return order


def list_my_orders(db: Session, current_user: dict) -> list[Order]:
    # List user orders (excluding failed).
    user_profile = fetch_user_profile_required(current_user["access_token"])
    
    return (
        db.query(Order)
        .filter(Order.user_id == user_profile["id"])
        .filter(Order.order_status != "failed")
        .order_by(Order.id.desc())
        .all()
    )


def get_my_order(db: Session, current_user: dict, order_id: int) -> Order | None:
    # Retrieve a single user order.
    user_profile = fetch_user_profile_required(current_user["access_token"])
    
    order = (
        db.query(Order)
        .filter(Order.id == order_id, Order.user_id == user_profile["id"])
        .first()
    )
    
    if not order or order.order_status == "failed":
        return None
    
    return order


def add_item_to_order(
    db: Session,
    current_user: dict,
    order_id: int,
    product_id: int,
    quantity: int,
) -> Order:
    # Add a new product to an existing order.
    if quantity <= 0:
        raise ValueError("Quantity must be greater than zero.")
    
    user_profile = fetch_user_profile_required(current_user["access_token"])
    
    order = (
        db.query(Order)
        .filter(Order.id == order_id, Order.user_id == user_profile["id"])
        .first()
    )
    
    if not order or order.order_status == "failed":
        raise ValueError("Order not found.")
    
    if order.payment_status:
        raise ValueError("This order has been paid and cannot be changed.")
    
    if order.order_status != "pending":
        raise ValueError("You can only add items to a pending order.")
    
    product = fetch_product_info(product_id)
    
    existing = next((x for x in order.items if x.product_id == product_id), None)
    if existing:
        new_qty = existing.quantity + quantity
        return update_item_quantity(db, current_user, order_id, product_id, new_qty)
    
    item = OrderItem(
        product_id=product_id,
        product_name=product.get("name"),
        product_category=product.get("category"),
        unit_price=Decimal(str(product.get("price", 0))),
        quantity=quantity,
    )
    
    order.items.append(item)
    order.total_price = _recalc_total(order)
    
    db.commit()
    db.refresh(order)
    
    return order


def update_item_quantity(
    db: Session,
    current_user: dict,
    order_id: int,
    product_id: int,
    quantity: int,
) -> Order:
    # Update the quantity of a product in an order.
    if quantity <= 0:
        raise ValueError("Quantity must be greater than zero.")
    
    user_profile = fetch_user_profile_required(current_user["access_token"])
    
    order = (
        db.query(Order)
        .filter(Order.id == order_id, Order.user_id == user_profile["id"])
        .first()
    )
    
    if not order or order.order_status == "failed":
        raise ValueError("Order not found.")
    
    if order.payment_status:
        raise ValueError("This order has been paid and cannot be changed.")
    
    if order.order_status != "pending":
        raise ValueError("You can only modify a pending order.")
    
    item = next((x for x in order.items if x.product_id == product_id), None)
    if not item:
        raise ValueError("This product is not in the order.")
    
    product = fetch_product_info(product_id)
    
    item.product_name = product.get("name")
    item.product_category = product.get("category")
    item.unit_price = Decimal(str(product.get("price", 0)))
    item.quantity = quantity
    
    order.total_price = _recalc_total(order)
    
    db.commit()
    db.refresh(order)
    
    return order


def delete_item_from_order(
    db: Session,
    current_user: dict,
    order_id: int,
    product_id: int,
) -> Order:
    # Delete a product from an order.
    user_profile = fetch_user_profile_required(current_user["access_token"])
    
    order = (
        db.query(Order)
        .filter(Order.id == order_id, Order.user_id == user_profile["id"])
        .first()
    )
    
    if not order or order.order_status == "failed":
        raise ValueError("Order not found.")
    
    if order.payment_status:
        raise ValueError("This order has been paid and cannot be changed.")
    
    if order.order_status != "pending":
        raise ValueError("You can only remove items from a pending order.")
    
    item = next((x for x in order.items if x.product_id == product_id), None)
    if not item:
        raise ValueError("This product is not in the order.")
    
    order.items.remove(item)
    
    if len(order.items) == 0:
        db.delete(order)
        db.commit()
        raise ValueError("Last item removed; the order was also deleted.")
    
    order.total_price = _recalc_total(order)
    
    db.commit()
    db.refresh(order)
    
    return order


def delete_order_by_user(db: Session, current_user: dict, order_id: int) -> None:
    # Delete an order completely by the user.
    user_profile = fetch_user_profile_required(current_user["access_token"])
    
    order = (
        db.query(Order)
        .filter(Order.id == order_id, Order.user_id == user_profile["id"])
        .first()
    )
    
    if not order or order.order_status == "failed":
        raise ValueError("Order not found.")
    
    if order.payment_status:
        raise ValueError("Paid orders cannot be deleted.")
    
    if order.order_status == "pending_payment":
        try:
            release_inventory(order.id)
        except Exception:
            pass
    
    db.delete(order)
    db.commit()


def checkout_order(db: Session, current_user: dict, order_id: int) -> Order:
    # Proceed to payment (checkout).
    user_profile = fetch_user_profile_required(current_user["access_token"])
    
    order = (
        db.query(Order)
        .filter(Order.id == order_id, Order.user_id == user_profile["id"])
        .first()
    )
    
    if not order or order.order_status == "failed":
        raise ValueError("Order not found.")
    
    if order.payment_status:
        raise ValueError("This order has already been paid.")
    
    if order.order_status == "pending_payment":
        raise ValueError("This order has already been checked out. Please go to the payment page.")
    
    if len(order.items) == 0:
        raise ValueError("Order has no items.")
    
    for item in order.items:
        product = fetch_product_info(item.product_id)
        item.product_name = product.get("name")
        item.product_category = product.get("category")
        item.unit_price = Decimal(str(product.get("price", 0)))
    
    order.total_price = _recalc_total(order)
    
    if order.order_status == "pending":
        items_to_reserve = [
            {"product_id": item.product_id, "quantity": item.quantity}
            for item in order.items
        ]
        
        reserve_inventory(order.id, items_to_reserve)
        order.order_status = "pending_payment"
    
    db.commit()
    db.refresh(order)
    
    return order


def revert_to_pending(db: Session, order_id: int) -> Order | None:
    # Revert an order from pending_payment back to pending.
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        return None
    
    if order.order_status == "pending_payment" and not order.payment_status:
        order.order_status = "pending"
        db.commit()
        db.refresh(order)
    
    return order


# ==================== Internal Operations ====================

def mark_payment_succeeded(db: Session, order_id: int) -> Order | None:
    # Mark payment as successful.
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        return None
    
    if order.payment_status:
        return order
    
    order.payment_status = True
    order.order_status = "confirmed"
    db.commit()
    db.refresh(order)
    
    try:
        commit_inventory(order.id)
    except Exception as e:
        order.payment_status = False
        order.order_status = "failed"
        db.commit()
        raise e
    
    order.order_status = "processing"
    db.commit()
    db.refresh(order)
    
    try:
        publish_event("order.processing", {
            "order_id": order.id,
            "user_id": order.user_id,
            "user_email": "test@example.com",
            "total_price": float(order.total_price),
            "full_name": order.full_name,
        })
    except Exception:
        pass
    
    return order


def mark_payment_failed(db: Session, order_id: int) -> Order | None:
    # Mark payment as failed.
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        return None
    
    if order.payment_status:
        raise ValueError("This order has been paid.")
    
    if order.order_status == "pending_payment":
        try:
            release_inventory(order.id)
        except Exception:
            pass
    
    order.order_status = "failed"
    order.payment_status = False
    
    db.commit()
    db.refresh(order)
    
    return order


# ==================== Admin Operations ====================

def admin_list_orders(db: Session) -> list[Order]:
    # List all orders.
    return db.query(Order).order_by(Order.id.desc()).all()


def admin_get_order(db: Session, order_id: int) -> Order | None:
    # Retrieve a single order.
    return db.query(Order).filter(Order.id == order_id).first()


def admin_list_orders_by_user(db: Session, user_id: int) -> list[Order]:
    # List orders of a specific user.
    return (
        db.query(Order)
        .filter(Order.user_id == user_id)
        .order_by(Order.id.desc())
        .all()
    )