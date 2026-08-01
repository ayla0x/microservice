# Reservation model for Product Service.

# Reserve/Release/Commit workflow:
# - reserve: create/update reservation rows (NO stock decrement)
# - commit: decrement stock and remove/adjust reservation
# - release: remove/adjust reservation (NO stock change)


from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Integer, String, UniqueConstraint, Index, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Reservation(Base):
    __tablename__ = "reservations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    order_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    product_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True
    )

    quantity: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    # Status can be: reserved | committed | released. Typically we keep rows as reserved and clean them up on commit/release.
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="reserved", index=True)

    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    __table_args__ = (
        UniqueConstraint("order_id", "product_id", name="uq_reservation_order_product"),
        Index("ix_reservation_product_status_expires", "product_id", "status", "expires_at"),
    )
