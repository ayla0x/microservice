from contextlib import asynccontextmanager
import time

from fastapi import FastAPI
from sqlalchemy.exc import OperationalError

from app.api.v1.api import api_router
from app.db.session import engine
from app.db.base import Base

from app.models.user import User  # noqa: F401


def _init_db_with_retry() -> None:
    # Since Postgres may become ready a few seconds later, we create tables with retry here.
    # This prevents the service from crashing on startup if the database is not ready yet.
    for i in range(1, 31):
        try:
            Base.metadata.create_all(bind=engine)
            return
        except OperationalError:
            time.sleep(1)

    # If the database is still not ready after 30 seconds, raise an error.
    raise RuntimeError("Database is not ready after multiple retries.")


@asynccontextmanager
async def lifespan(app: FastAPI):
    _init_db_with_retry()
    yield


app = FastAPI(title="User Service", lifespan=lifespan)
app.include_router(api_router, prefix="/api/v1")
