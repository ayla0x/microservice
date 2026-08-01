# app/core/security.py
# Security:
# 1) Hash passwords using bcrypt
# 2) Create JWT access token with 30-minute expiration
# 3) Include required claims in the token:
#    - token_type: "access"
#    - sub: user identifier
#    - is_admin: admin status

from datetime import datetime, timedelta, timezone
from typing import Any, Dict

from jose import jwt
from passlib.context import CryptContext

from app.core.config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(plain_password: str) -> str:
    # Hash password to store in the database.
    return pwd_context.hash(plain_password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    # Verify password during login.
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(*, subject: str, is_admin: bool) -> str:
    # Create an access token valid for ACCESS_TOKEN_EXPIRE_MINUTES.
    # subject: usually user_id (as a string).
    # is_admin: used to determine access level in token claims.
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)

    payload: Dict[str, Any] = {
        "sub": subject,
        "is_admin": is_admin,
        "token_type": "access",
        "exp": expire,
    }

    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
