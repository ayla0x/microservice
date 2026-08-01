# Inventory management for Product Service.
#
# Reservation workflow (updated):
# - reserve: only creates a reservation, does not reduce stock
# - commit: reduces stock and removes the reservation
# - release: removes the reservation (stock remains unchanged)
# - expire: cleans up expired reservations

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.product import Product
from app.models.reservation import Reservation


def _now():
    return datetime.now(timezone.utc)


def _release_expired(db: Session) -> list[int]:
    # Find expired reservations and mark them.
    # Returns a list of order_ids whose reservations have expired.
    now = _now()
    expired = (
        db.query(Reservation)
        .filter(
            Reservation.status == "reserved",
            Reservation.expires_at.isnot(None),
            Reservation.expires_at < now
        )
        .all()
    )
    
    expired_order_ids = []
    
    for r in expired:
        r.status = "expired"
        db.add(r)
        
        if r.order_id not in expired_order_ids:
            expired_order_ids.append(r.order_id)
    
    if expired:
        db.commit()
    
    return expired_order_ids

from sqlalchemy import func
def get_available_stock(db: Session, product_id: int) -> int:
    # Calculate available stock: stock - active reservations.
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        return 0
    
    # Calculate sum of active (non-expired) reserved quantities.
    now = _now()
    reserved_qty = (
        db.query(Reservation)
        .filter(
            Reservation.product_id == product_id,
            Reservation.status == "reserved",
            Reservation.expires_at > now
        )
        .with_entities(Reservation.quantity)
        .all()
    )
    
    total_reserved = sum(r.quantity for r in reserved_qty)
    available = product.stock - total_reserved
    return max(0, available)


def reserve_stock(db: Session, order_id: int, items: list[dict]) -> dict:
    # Reserve stock (without decrementing stock):
    # - Only creates reservation rows.
    # - Does not decrement stock.
    # - Idempotent: if already reserved with the same quantity -> OK.
    # First, clean up expired reservations.
    _release_expired(db)

    ttl = timedelta(minutes=settings.RESERVATION_TTL_MINUTES)
    expires_at = _now() + ttl

    # Lock reservations for this order.
    existing_rows = (
        db.query(Reservation)
        .filter(Reservation.order_id == order_id)
        .with_for_update()
        .all()
    )
    existing_map = {(r.product_id): r for r in existing_rows}

    # First, check all items to ensure there is enough available stock.
    for it in items:
        pid = int(it["product_id"])
        qty = int(it["quantity"])

        r = existing_map.get(pid)
        if r and r.status in ("reserved", "committed"):
            if r.quantity != qty:
                raise HTTPException(
                    status_code=409,
                    detail=f"A reservation with a different quantity already exists for product {pid}."
                )
            continue

        product = db.query(Product).filter(Product.id == pid).with_for_update().first()
        if not product:
            raise HTTPException(status_code=404, detail=f"Product {pid} not found.")
        
        # Compute available = stock - sum of active reservations.
        reserved_total = (
            db.query(Reservation)
            .filter(
                Reservation.product_id == pid,
                Reservation.status == "reserved",
                Reservation.expires_at >= _now()
            )
            # .with_entities(db.func.sum(Reservation.quantity))
            .with_entities(func.sum(Reservation.quantity))
            .scalar() or 0
        )
        
        available = product.stock - reserved_total
        
        if qty > available:
            raise HTTPException(
                status_code=409,
                detail=f"Insufficient stock for product {pid}. Available: {available}."
            )

    # If all checks pass, create reservations (without changing stock).
    for it in items:
        pid = int(it["product_id"])
        qty = int(it["quantity"])

        r = existing_map.get(pid)
        if r and r.status in ("reserved", "committed"):
            # Idempotent - only refresh expires_at for active reservations.
            if r.status == "reserved":
                r.expires_at = expires_at
                db.add(r)
            continue

        if r:
            r.quantity = qty
            r.status = "reserved"
            r.expires_at = expires_at
            db.add(r)
        else:
            db.add(
                Reservation(
                    order_id=order_id,
                    product_id=pid,
                    quantity=qty,
                    status="reserved",
                    expires_at=expires_at
                )
            )

    db.commit()
    return {"order_id": order_id, "expires_at": expires_at.isoformat()}


def commit_reservation(db: Session, order_id: int) -> dict:
    # Finalize reservation after successful payment:
    # - Decrement stock.
    # - Mark reservations as committed.
    rows = db.query(Reservation).filter(Reservation.order_id == order_id).with_for_update().all()
    if not rows:
        raise HTTPException(status_code=404, detail="No reservation found for this order.")

    for r in rows:
        if r.status == "reserved":
            # Decrement stock.
            product = db.query(Product).filter(Product.id == r.product_id).with_for_update().first()
            if product:
                if product.stock < r.quantity:
                    raise HTTPException(
                        status_code=409,
                        detail=f"Insufficient stock for product {r.product_id}."
                    )
                product.stock -= r.quantity
                db.add(product)
            
            r.status = "committed"
            db.add(r)
        elif r.status in ("released", "expired"):
            raise HTTPException(status_code=409, detail="Reservation is not active.")
    
    db.commit()
    return {"order_id": order_id, "status": "committed"}


def release_reservation(db: Session, order_id: int) -> dict:
    # Cancel reservation without changing stock.
    # Only affects reservation records.
    rows = db.query(Reservation).filter(Reservation.order_id == order_id).with_for_update().all()
    if not rows:
        # Idempotent.
        return {"order_id": order_id, "status": "released"}

    for r in rows:
        if r.status == "reserved":
            r.status = "released"
            db.add(r)
        elif r.status == "committed":
            raise HTTPException(status_code=409, detail="Cannot release a committed reservation.")

    db.commit()
    return {"order_id": order_id, "status": "released"}


def cleanup_expired_reservations(db: Session) -> list[int]:
    # Cleanup function for background task: return list of order_ids whose reservations have expired.
    return _release_expired(db)
