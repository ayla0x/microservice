# Stripe payment integration for Payment Service.

import stripe
from fastapi import HTTPException, status

from app.core.config import settings

stripe.api_key = settings.STRIPE_SECRET_KEY


def create_checkout_session(order_id: int, amount: float, currency: str = "usd") -> dict:
    # Create Stripe Checkout Session.
    #
    # Args:
    #     order_id: order identifier
    #     amount: amount in local currency or USD
    #     currency: currency unit (usd, eur, ...)
    #
    # Returns:
    #     {
    #         "session_id": "cs_...",
    #         "url": "https://checkout.stripe.com/...",
    #     }
    try:
        # Convert amount to cents (Stripe works with the smaller unit)
        amount_cents = int(amount * 100)
        
        session = stripe.checkout.Session.create(
            payment_method_types=["card"],
            line_items=[
                {
                    "price_data": {
                        "currency": currency,
                        "product_data": {
                            "name": f"Order #{order_id}",
                            "description": f"Payment for order #{order_id}",
                        },
                        "unit_amount": amount_cents,
                    },
                    "quantity": 1,
                }
            ],
            mode="payment",
            success_url=f"{settings.PAYMENT_SUCCESS_URL}?session_id={{CHECKOUT_SESSION_ID}}&order_id={order_id}",
            cancel_url=f"{settings.PAYMENT_CANCEL_URL}?session_id={{CHECKOUT_SESSION_ID}}&order_id={order_id}",
            # cancel_url=f"{settings.PAYMENT_CANCEL_URL}?order_id={order_id}",
            metadata={
                "order_id": str(order_id),
            },
        )
        
        return {
            "session_id": session.id,
            "url": session.url,
        }
        
    except stripe.error.StripeError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error creating Stripe session: {str(e)}",
        )


def verify_payment_session(session_id: str) -> dict:
    # Check payment status using session_id.
    #
    # Returns:
    #     {
    #         "status": "paid" | "unpaid" | "incomplete",
    #         "order_id": 123,
    #         "amount_total": 5000,
    #     }
    try:
        session = stripe.checkout.Session.retrieve(session_id)
        
        # Determine status
        if session.payment_status == "paid":
            status_val = "paid"
        elif session.status == "complete" and session.payment_status == "paid":
            status_val = "paid"
        elif session.status == "open":
            status_val = "incomplete"  # Not paid yet
        else:
            status_val = "unpaid"
        
        return {
            "status": status_val,
            "order_id": int(session.metadata.get("order_id", 0)),
            "amount_total": session.amount_total / 100 if session.amount_total else 0,
        }
        
    except stripe.error.StripeError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error verifying Stripe session: {str(e)}",
        )


def handle_webhook_event(payload: bytes, sig_header: str) -> dict:
    # Process Webhook from Stripe.
    #
    # This function handles real-time events from Stripe.
    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, settings.STRIPE_WEBHOOK_SECRET
        )
        
        if event["type"] == "checkout.session.completed":
            session = event["data"]["object"]
            
            return {
                "event_type": "payment_succeeded",
                "order_id": int(session.metadata.get("order_id", 0)),
                "session_id": session.id,
            }
        
        elif event["type"] == "checkout.session.expired":
            session = event["data"]["object"]
            
            return {
                "event_type": "payment_failed",
                "order_id": int(session.metadata.get("order_id", 0)),
                "session_id": session.id,
            }
        
        return {"event_type": "unknown"}
        
    except stripe.error.SignatureVerificationError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid Webhook signature.",
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error processing Webhook: {str(e)}",
        )

