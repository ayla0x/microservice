from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.core.config import settings

engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,  # Prevent errors from dead connections.
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db():
    # Dependency for injecting a database Session into endpoints.
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
