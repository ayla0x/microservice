# External API calls from Payment Service to other services.

import httpx
from fastapi import HTTPException, status

from app.core.config import settings


def _get_headers() -> dict:
    # Internal headers for inter-service communication.
    return {"X-Internal-Token": settings.INTERNAL_API_KEY}


def _get_timeout() -> httpx.Timeout:
    return httpx.Timeout(settings.HTTP_TIMEOUT_SECONDS)


# ==================== User Service ====================

def verify_user_token(token: str) -> dict:
    # Verify the validity of the user token.
    try:
        with httpx.Client(timeout=_get_timeout()) as client:
            response = client.get(
                f"{settings.USER_SERVICE_URL}/api/v1/users/me",
                headers={"Authorization": f"Bearer {token}"},
            )
            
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
            
            return response.json()
            
    except httpx.RequestError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="User Service is unavailable.",
        )


# ==================== Order Service ====================

def get_order_info(order_id: int) -> dict:
    # Retrieve order information from the Order Service.
    try:
        with httpx.Client(timeout=_get_timeout()) as client:
            response = client.get(
                f"{settings.ORDER_SERVICE_URL}/api/v1/internal/orders/{order_id}",
                headers=_get_headers(),
            )
            
            if response.status_code == 404:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Order not found.",
                )
            
            if response.status_code >= 400:
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="Error communicating with Order Service.",
                )
            
            return response.json()
            
    except httpx.RequestError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Order Service is unavailable.",
        )


def notify_payment_success(order_id: int) -> None:
    # Notify Order Service of successful payment.
    try:
        with httpx.Client(timeout=_get_timeout()) as client:
            response = client.post(
                f"{settings.ORDER_SERVICE_URL}/api/v1/internal/orders/{order_id}/payment-succeeded",
                headers=_get_headers(),
            )
            
            if response.status_code >= 400:
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="Error notifying Order Service.",
                )
            
    except httpx.RequestError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Order Service is unavailable.",
        )


def notify_payment_failure(order_id: int) -> None:
    # Notify Order Service of failed payment.
    try:
        with httpx.Client(timeout=_get_timeout()) as client:
            response = client.post(
                f"{settings.ORDER_SERVICE_URL}/api/v1/internal/orders/{order_id}/payment-failed",
                headers=_get_headers(),
            )
            
            if response.status_code >= 400:
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="Error notifying Order Service.",
                )
            
    except httpx.RequestError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Order Service is unavailable.",
        )