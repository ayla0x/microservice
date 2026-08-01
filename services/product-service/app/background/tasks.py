# Background tasks for Product Service.
# This task cleans up expired reservations every 10 seconds
# and notifies the Order Service to revert the order to pending.

import time
import threading

import httpx

from app.core.config import settings
from app.db.session import SessionLocal
from app.services.inventory import cleanup_expired_reservations


def _notify_order_service_revert(order_id: int) -> None:
    # Notify Order Service that a reservation has expired.
    try:
        url = f"{settings.ORDER_SERVICE_URL}/api/v1/internal/orders/{order_id}/reservation-expired"
        headers = {"X-Internal-Token": settings.INTERNAL_API_KEY}
        
        with httpx.Client(timeout=5.0) as client:
            response = client.post(url, headers=headers)
            
            if response.status_code >= 400:
                pass
    
    except Exception:
        pass


def start_cleanup_task():
    # Start a background task to clean up expired reservations.
    def _run():
        while True:
            try:
                db = SessionLocal()
                try:
                    expired_order_ids = cleanup_expired_reservations(db)
                    
                    for order_id in expired_order_ids:
                        _notify_order_service_revert(order_id)
                
                finally:
                    db.close()
            
            except Exception:
                pass
            
            time.sleep(10)
    
    thread = threading.Thread(target=_run, daemon=True)
    thread.start()