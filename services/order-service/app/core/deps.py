# Authorization for Order Service
# - Only HTTP Bearer => Swagger will show only one token field
# - Token validation and role determination (admin/user) is done via User Service
# - get_current_admin allows access only if is_admin=True


from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.services.external import fetch_user_profile

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
) -> dict:
    # Returns the current user based on access token
    # Output: JSON returned by User Service (including id, is_admin, etc.)
    # 401 if token is missing
    # 401 if token is invalid
    if credentials is None or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Access token not provided.",
        )

    token = credentials.credentials

    try:
        user_data = fetch_user_profile(token)
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token or verification failed.",
        )

    # For compatibility with different code sections
    user_data["token"] = token
    user_data["access_token"] = token
    return user_data


def get_current_admin(current_user: dict = Depends(get_current_user)) -> dict:
    # Only admin can access
    if not current_user.get("is_admin", False):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access only.",
        )
    return current_user