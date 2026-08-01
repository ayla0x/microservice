## Authorization for Product Service.
## - Only one field in Swagger for Authorize => HTTP Bearer.
## - Token must be valid (signature/expiration/structure).
## - token_type must be "access".
## - For sensitive endpoints, is_admin must be True.

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt

from app.core.config import settings

bearer_scheme = HTTPBearer(auto_error=False)


def get_token_payload(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
) -> dict:
    # Extract and validate the token payload.
    # Only the token from the Authorization header is required; no other data is needed.
    if credentials is None or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Access token was not provided.",
        )

    token = credentials.credentials

    try:
        payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token is invalid or has expired.",
        )

    if payload.get("token_type") != "access":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token type is not valid.",
        )

    return payload


def require_admin_token(payload: dict = Depends(get_token_payload)) -> dict:
    # Admin guard: allow access only if the is_admin claim is True.
    if not payload.get("is_admin", False):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This operation is only allowed for admin users.",
        )
    return payload
