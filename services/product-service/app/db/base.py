from sqlalchemy.orm import DeclarativeBase

# SQLAlchemy Base class for defining ORM models.
# Important:
# For Base.metadata.create_all(...) to be able to create tables,
# models must be imported once so they get registered in the metadata.


class Base(DeclarativeBase):
    """Declarative Base for all ORM models."""
    pass


# -------------------------
# Import ORM models to register them in SQLAlchemy metadata
# -------------------------
# If Reservation has not been created yet, this try/except import prevents crashes.
try:
    from app.models.product import Product  # noqa: F401
except Exception:
    pass

try:
    from app.models.reservation import Reservation  # noqa: F401
except Exception:
    pass
