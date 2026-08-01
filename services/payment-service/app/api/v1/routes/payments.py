## Payment Service API routes.

from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Request, Header
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_admin
from app.db.session import get_db
from app.models.payment import Payment
from app.schemas.payment import PaymentPublic
from app.services.stripe_service import (
    create_checkout_session,
    verify_payment_session,
    handle_webhook_event,
)
from app.services.external import (
    verify_user_token,
    get_order_info,
    notify_payment_success,
    notify_payment_failure,
)

router = APIRouter(prefix="/payments", tags=["payments"])
bearer = HTTPBearer(auto_error=True)


# ==================== Schemas ====================

class CreatePaymentRequest(BaseModel):
    order_id: int


class VerifyPaymentRequest(BaseModel):
    session_id: str


# ==================== Helper Functions ====================

def _save_payment(
    db: Session,
    order_id: int,
    total_price: float,
    is_successful: bool,
    tracking_code: str | None = None,
    stripe_session_id: str | None = None,
) -> Payment:
    # Save a payment transaction in the database.
    payment = Payment(
        order_id=order_id,
        total_price=Decimal(str(total_price)),
        is_successful=is_successful,
        tracking_code=tracking_code,
        stripe_session_id=stripe_session_id,
        payment_method="stripe",
    )
    db.add(payment)
    db.commit()
    db.refresh(payment)
    return payment


# ==================== Endpoints ====================

@router.post("/create-checkout")
def create_payment_checkout(
    req: CreatePaymentRequest,
    cred: HTTPAuthorizationCredentials = Depends(bearer),
    db: Session = Depends(get_db),
):
    # Create a Stripe Checkout Session for paying an order.
    token = cred.credentials
    
    user = verify_user_token(token)
    order = get_order_info(req.order_id)
    
    if int(order["user_id"]) != int(user["id"]):
        raise HTTPException(status_code=403, detail="This order does not belong to you.")
    
    if order["order_status"] not in ["pending_payment"]:
        raise HTTPException(
            status_code=409,
            detail="This order is not payable. Please checkout first.",
        )
    
    if order["payment_status"]:
        raise HTTPException(status_code=409, detail="This order has already been paid.")
    
    total_price = float(order["total_price"])
    session = create_checkout_session(req.order_id, total_price, currency="usd")
    
    return session


@router.post("/verify")
def verify_payment(
    req: VerifyPaymentRequest,
    cred: HTTPAuthorizationCredentials = Depends(bearer),
    db: Session = Depends(get_db),
):
    # Verify payment status and notify the Order Service.
    token = cred.credentials
    user = verify_user_token(token)
    
    payment_info = verify_payment_session(req.session_id)
    order_id = payment_info["order_id"]
    
    order = get_order_info(order_id)
    
    if int(order["user_id"]) != int(user["id"]):
        raise HTTPException(
            status_code=403,
            detail="This session_id does not belong to your order.",
        )
    
    if payment_info.get("status") == "incomplete":
        raise HTTPException(
            status_code=400,
            detail="The payment is not completed yet. Please go to the payment page first.",
        )
    
    if payment_info["status"] == "paid":
        _save_payment(
            db=db,
            order_id=order_id,
            total_price=payment_info["amount_total"],
            is_successful=True,
            tracking_code=req.session_id,
            stripe_session_id=req.session_id,
        )
        
        notify_payment_success(order_id)
        
        return {
            "success": True,
            "message": "Payment completed successfully.",
            "order_id": order_id,
        }
    else:
        _save_payment(
            db=db,
            order_id=order_id,
            total_price=payment_info.get("amount_total", 0),
            is_successful=False,
            tracking_code=req.session_id,
            stripe_session_id=req.session_id,
        )
        
        notify_payment_failure(order_id)
        
        return {
            "success": False,
            "message": "Payment was not completed.",
            "order_id": order_id,
        }


@router.post("/webhook")
async def stripe_webhook(
    request: Request,
    stripe_signature: str = Header(None, alias="Stripe-Signature"),
    db: Session = Depends(get_db),
):
    # Webhook endpoint to receive real-time events from Stripe.
    payload = await request.body()
    
    if not stripe_signature:
        raise HTTPException(status_code=400, detail="Webhook signature not found.")
    
    event = handle_webhook_event(payload, stripe_signature)
    
    if event["event_type"] == "payment_succeeded":
        order_id = event["order_id"]
        session_id = event.get("session_id")
        
        try:
            order = get_order_info(order_id)
            _save_payment(
                db=db,
                order_id=order_id,
                total_price=float(order["total_price"]),
                is_successful=True,
                tracking_code=session_id,
                stripe_session_id=session_id,
            )
        except Exception:
            pass
        
        notify_payment_success(order_id)
        
        return {"status": "success", "order_id": order_id}
    
    elif event["event_type"] == "payment_failed":
        order_id = event["order_id"]
        session_id = event.get("session_id")
        
        try:
            order = get_order_info(order_id)
            _save_payment(
                db=db,
                order_id=order_id,
                total_price=float(order["total_price"]),
                is_successful=False,
                tracking_code=session_id,
                stripe_session_id=session_id,
            )
        except Exception:
            pass
        
        notify_payment_failure(order_id)
        
        return {"status": "failed", "order_id": order_id}
    
    return {"status": "ignored"}


@router.get("/admin/all", response_model=list[PaymentPublic])
def admin_list_all_payments(
    db: Session = Depends(get_db),
    _: dict = Depends(require_admin),
):
    # List all payments (successful and failed) - admin only.
    payments = db.query(Payment).order_by(Payment.id.desc()).all()
    return payments
