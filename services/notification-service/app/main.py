# Notification Service - RabbitMQ Consumer.

import json
import time

import pika

from app.config import settings
from app.email_sender import send_email


def handle_order_processing(payload: dict) -> None:
    # Send email for a completed order.
    order_id = payload.get("order_id")
    user_email = payload.get("user_email", "test@example.com")
    full_name = payload.get("full_name", "Dear Customer")
    total_price = payload.get("total_price", 0)
    
    subject = f"Your order has been completed - Order #{order_id}"
    body = f"""
    <html>
    <body style="font-family: Tahoma, Arial, sans-serif; direction: rtl; text-align: right;">
        <div style="max-width: 600px; margin: 0 auto; padding: 20px; border: 1px solid #ddd; border-radius: 8px;">
            <h2 style="color: #4CAF50;">✅ Your order has been successfully completed!</h2>
            
            <p>Hello <strong>{full_name}</strong>,</p>
            
            <p>Your payment was successful and your order is being processed.</p>
            
            <div style="background: #f5f5f5; padding: 15px; border-radius: 5px; margin: 20px 0;">
                <p style="margin: 5px 0;"><strong>Order Number:</strong> {order_id}</p>
                <p style="margin: 5px 0;"><strong>Amount Paid:</strong> ${total_price:.2f}</p>
                <p style="margin: 5px 0;"><strong>Status:</strong> Processing</p>
            </div>
            
            <p>Your order will be ready for shipment soon.</p>
            
            <hr style="margin: 20px 0; border: none; border-top: 1px solid #ddd;">
            
            <p style="color: #777; font-size: 12px;">
                Thank you for your purchase<br>
                Support Team
            </p>
        </div>
    </body>
    </html>
    """
    
    send_email(user_email, subject, body)


def handle_payment_failed(payload: dict) -> None:
    # Send email for a failed payment.
    order_id = payload.get("order_id")
    user_email = payload.get("user_email", "test@example.com")
    
    subject = f"Payment Failed - Order #{order_id}"
    body = f"""
    <html>
    <body style="font-family: Tahoma, Arial, sans-serif; direction: rtl; text-align: right;">
        <div style="max-width: 600px; margin: 0 auto; padding: 20px; border: 1px solid #ddd; border-radius: 8px;">
            <h2 style="color: #f44336;">❌ Your payment was not successful</h2>
            
            <p>Unfortunately, the payment for order <strong>{order_id}</strong> encountered an error.</p>
            
            <p>Please try again or contact support.</p>
            
            <hr style="margin: 20px 0; border: none; border-top: 1px solid #ddd;">
            
            <p style="color: #777; font-size: 12px;">
                Support Team
            </p>
        </div>
    </body>
    </html>
    """
    
    send_email(user_email, subject, body)


def start_consumer():
    # Start RabbitMQ consumer for notification events.
    while True:
        try:
            connection = pika.BlockingConnection(pika.URLParameters(settings.RABBITMQ_URL))
            channel = connection.channel()
            
            channel.exchange_declare(
                exchange=settings.RABBITMQ_EXCHANGE,
                exchange_type="topic",
                durable=True
            )
            
            queue_processing = "notification_order_processing"
            channel.queue_declare(queue=queue_processing, durable=True)
            channel.queue_bind(
                exchange=settings.RABBITMQ_EXCHANGE,
                queue=queue_processing,
                routing_key="order.processing"
            )
            
            queue_failed = "notification_payment_failed"
            channel.queue_declare(queue=queue_failed, durable=True)
            channel.queue_bind(
                exchange=settings.RABBITMQ_EXCHANGE,
                queue=queue_failed,
                routing_key="payment.failed"
            )
            
            def callback_processing(ch, method, properties, body):
                try:
                    payload = json.loads(body.decode("utf-8"))
                    handle_order_processing(payload)
                    ch.basic_ack(delivery_tag=method.delivery_tag)
                except Exception:
                    ch.basic_nack(delivery_tag=method.delivery_tag, requeue=False)
            
            def callback_failed(ch, method, properties, body):
                try:
                    payload = json.loads(body.decode("utf-8"))
                    handle_payment_failed(payload)
                    ch.basic_ack(delivery_tag=method.delivery_tag)
                except Exception:
                    ch.basic_nack(delivery_tag=method.delivery_tag, requeue=False)
            
            channel.basic_qos(prefetch_count=1)
            channel.basic_consume(queue=queue_processing, on_message_callback=callback_processing)
            channel.basic_consume(queue=queue_failed, on_message_callback=callback_failed)
            
            channel.start_consuming()
        
        except Exception:
            time.sleep(5)


if __name__ == "__main__":
    start_consumer()