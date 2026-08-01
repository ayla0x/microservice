# RabbitMQ publisher for Order Service
# Event publishing:
# - order.processing: when an order is finalized (for Notification)


import json
import pika
from app.core.config import settings


def publish_event(event_type: str, payload: dict) -> None:
    # Publish an event to RabbitMQ
    # Args:
    #   event_type: type of the event (e.g., order.processing)
    #   payload: event data
    try:
        connection = pika.BlockingConnection(pika.URLParameters(settings.RABBITMQ_URL))
        channel = connection.channel()
        
        channel.exchange_declare(
            exchange=settings.RABBITMQ_EXCHANGE,
            exchange_type="topic",
            durable=True
        )
        
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        
        channel.basic_publish(
            exchange=settings.RABBITMQ_EXCHANGE,
            routing_key=event_type,
            body=body,
            properties=pika.BasicProperties(delivery_mode=2),  # persistent message
        )
        
        channel.close()
        connection.close()
    
    except Exception as e:
        # Should not cause the order to fail
        pass