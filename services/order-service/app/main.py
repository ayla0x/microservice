# Order Service main application.
from contextlib import asynccontextmanager
import time

from fastapi import FastAPI
from sqlalchemy.exc import OperationalError

from app.api.v1.api import api_router
from app.db.base import Base
from app.db.session import engine

# Import models to register them
from app.models.order import Order, OrderItem  # noqa: F401


def _init_db_with_retry() -> None:
    # Create tables with retry in case the database is not immediately ready.
    for i in range(1, 31):
        try:
            Base.metadata.create_all(bind=engine)
            return
        except OperationalError as e:
            time.sleep(1)
    
    raise RuntimeError("Database is not ready after multiple retries.")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Manage the application lifecycle.
    _init_db_with_retry()
    yield


app = FastAPI(title="Order Service", lifespan=lifespan)
app.include_router(api_router, prefix="/api/v1")
