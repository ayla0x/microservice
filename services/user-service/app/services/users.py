# app/services/users.py
# Service layer (Business/CRUD):
# - Registration (with unique email + hashed password)
# - Authentication for login
# - Update user information
# - Change password
# - Delete account (by the user)
# - Admin operations: list users / delete by id

from sqlalchemy.orm import Session
from app.models.user import User
from app.core.security import hash_password, verify_password


def get_user_by_email(db: Session, email: str) -> User | None:
    # Fetch a user by email.
    return db.query(User).filter(User.email == email).first()


def create_user(db: Session, *, email: str, password: str) -> User:
    # Create a new user with a unique email and hashed password.
    user = User(
        email=email,
        password=hash_password(password),
        is_admin=False,  # Default to regular user.
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def authenticate_user(db: Session, *, email: str, password: str) -> User | None:
    # Authenticate user by email and password.
    user = get_user_by_email(db, email)
    if not user:
        return None

    if not verify_password(password, user.password):
        return None

    return user


def update_profile(
    db: Session,
    *,
    user: User,
    full_name: str | None = None,
    phone_number: str | None = None,
    address: str | None = None,
    postal_code: str | None = None,
) -> User:
    # Update only profile fields (not email or is_admin).
    if full_name is not None:
        user.full_name = full_name
    if phone_number is not None:
        user.phone_number = phone_number
    if address is not None:
        user.address = address
    if postal_code is not None:
        user.postal_code = postal_code

    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def update_password(db: Session, *, user: User, new_password: str) -> None:
    # Update user password (hashed).
    user.password = hash_password(new_password)
    db.add(user)
    db.commit()


def delete_user(db: Session, *, user: User) -> None:
    # Delete a user instance.
    db.delete(user)
    db.commit()


def delete_user_by_id(db: Session, *, user_id: int) -> bool:
    # Delete a user by id, returning True if deleted.
    u = db.query(User).filter(User.id == user_id).first()
    if not u:
        return False
    db.delete(u)
    db.commit()
    return True


def list_users(db: Session) -> list[User]:
    # List all users ordered by id.
    return db.query(User).order_by(User.id.asc()).all()
