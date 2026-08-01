# User model for the UserService.
#
# Columns according to project requirements:
# - id
# - full_name
# - email (Unique)
# - password (stored hashed in the database)
# - phone_number
# - address
# - postal_code
# - is_admin (default False; True only for admin)

from sqlalchemy import Boolean, Column, Integer, String
from app.db.base import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)

    full_name = Column(String(200), nullable=True)

    # Email must be unique and is used for login.
    email = Column(String(320), unique=True, index=True, nullable=False)

    # This column is named "password" but stores the hashed value.
    password = Column(String(255), nullable=False)

    phone_number = Column(String(50), nullable=True)
    address = Column(String(500), nullable=True)
    postal_code = Column(String(20), nullable=True)

    # True only for admin users; False for regular users.
    is_admin = Column(Boolean, nullable=False, default=False)
