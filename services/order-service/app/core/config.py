# Order Service settings via environment variables.

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    DATABASE_URL: str

    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"

    # Base URLs for internal service calls
    USER_SERVICE_URL: str = "http://user_service:8000"
    PRODUCT_SERVICE_URL: str = "http://product_service:8001"
    PAYMENT_SERVICE_URL: str = "http://payment_service:8003"

    # Internal API security
    INTERNAL_API_KEY: str = "INTERNAL_CHANGE_ME"

    # Synchronous safety knobs
    HTTP_TIMEOUT_SECONDS: float = 5.0
    
    # RabbitMQ (برای Notification Service)
    RABBITMQ_URL: str = "amqp://guest:guest@rabbitmq:5672/"
    RABBITMQ_EXCHANGE: str = "events"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
