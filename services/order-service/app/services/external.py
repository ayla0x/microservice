# External API calls from Order Service to other services


import httpx
from fastapi import HTTPException, status

from app.core.config import settings


def _get_headers() -> dict:
    # Internal headers for inter-service communication
    return {"X-Internal-Token": settings.INTERNAL_API_KEY}


def _get_timeout() -> httpx.Timeout:
    # Return a client timeout object
    return httpx.Timeout(settings.HTTP_TIMEOUT_SECONDS)


# ==================== User Service ====================

def fetch_user_profile(access_token: str) -> dict:
    # Get user profile from User Service
    url = f"{settings.USER_SERVICE_URL}/api/v1/users/me"
    headers = {"Authorization": f"Bearer {access_token}"}
    
    try:
        with httpx.Client(timeout=_get_timeout()) as client:
            response = client.get(url, headers=headers)
            
            if response.status_code == 401:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid token.",
                )
            
            if response.status_code >= 400:
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="Error communicating with User Service.",
                )
            
            data = response.json()
            data["access_token"] = access_token
            data["token"] = access_token
            return data
            
    except httpx.RequestError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="User Service is unavailable.",
        )


def fetch_user_profile_required(access_token: str) -> dict:
    # Get user profile and check that all required fields are filled
    user = fetch_user_profile(access_token)
    
    required_fields = ["full_name", "phone_number", "address", "postal_code"]
    missing = [f for f in required_fields if not user.get(f)]
    
    if missing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"User profile is incomplete. Required fields: {', '.join(missing)}",
        )
    
    return user


# ==================== Product Service ====================

def fetch_product_info(product_id: int) -> dict:
    # Get product info from Product Service
    url = f"{settings.PRODUCT_SERVICE_URL}/api/v1/internal/products/{product_id}"
    headers = _get_headers()
    
    try:
        with httpx.Client(timeout=_get_timeout()) as client:
            response = client.get(url, headers=headers)
            
            if response.status_code == 404:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Product not found.",
                )
            
            if response.status_code >= 400:
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="Error communicating with Product Service.",
                )
            
            return response.json()
            
    except httpx.RequestError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Product Service is unavailable.",
        )


def reserve_inventory(order_id: int, items: list[dict]) -> dict:
    # Reserve inventory in Product Service
    url = f"{settings.PRODUCT_SERVICE_URL}/api/v1/internal/inventory/reserve"
    headers = _get_headers()
    payload = {
        "order_id": order_id,
        "items": items,
    }
    
    try:
        with httpx.Client(timeout=_get_timeout()) as client:
            response = client.post(url, json=payload, headers=headers)
            
            if response.status_code == 409:
                detail = response.json().get("detail", "Insufficient stock.")
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=detail,
                )
            
            if response.status_code >= 400:
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="Error reserving inventory.",
                )
            
            return response.json()
            
    except httpx.RequestError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Product Service is unavailable.",
        )


def commit_inventory(order_id: int) -> dict:
    # Commit (finalize) reserved inventory
    url = f"{settings.PRODUCT_SERVICE_URL}/api/v1/internal/inventory/commit"
    headers = _get_headers()
    payload = {"order_id": order_id}
    
    try:
        with httpx.Client(timeout=_get_timeout()) as client:
            response = client.post(url, json=payload, headers=headers)
            
            if response.status_code >= 400:
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="Error committing inventory.",
                )
            
            return response.json()
            
    except httpx.RequestError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Product Service is unavailable.",
        )


def release_inventory(order_id: int) -> dict:
    # Release reserved inventory
    url = f"{settings.PRODUCT_SERVICE_URL}/api/v1/internal/inventory/release"
    headers = _get_headers()
    payload = {"order_id": order_id}
    
    try:
        with httpx.Client(timeout=_get_timeout()) as client:
            response = client.post(url, json=payload, headers=headers)
            
            if response.status_code >= 400:
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="Error releasing inventory.",
                )
            
            return response.json()
            
    except httpx.RequestError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Product Service is unavailable.",
        )