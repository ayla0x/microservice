# Payment Service settings via environment variables.

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Database
    DATABASE_URL: str
    
    # Service URLs
    USER_SERVICE_URL: str = "http://user_service:8000"
    ORDER_SERVICE_URL: str = "http://order_service:8002"
    PRODUCT_SERVICE_URL: str = "http://product_service:8001"

    # Internal API security
    INTERNAL_API_KEY: str = "INTERNAL_CHANGE_ME"
    
    # JWT verification (shared with user-service)
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"

    # HTTP settings
    HTTP_TIMEOUT_SECONDS: int = 5

    # Stripe settings
    STRIPE_SECRET_KEY: str
    STRIPE_PUBLISHABLE_KEY: str
    STRIPE_WEBHOOK_SECRET: str = ""
    
    # Payment redirect URLs
    PAYMENT_SUCCESS_URL: str = "http://localhost:3000/payment/success"
    PAYMENT_CANCEL_URL: str = "http://localhost:3000/payment/cancel"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()