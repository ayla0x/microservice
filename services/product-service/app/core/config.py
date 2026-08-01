# Product Service settings via environment variables.


from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Database
    DATABASE_URL: str

    # JWT verification (shared with user-service)
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"

    # Internal API security
    INTERNAL_API_KEY: str = "INTERNAL_CHANGE_ME"

    # Reservation TTL (minutes) - e.g. 1 minute for payment.
    RESERVATION_TTL_MINUTES: int = 1
    
    # Order Service URL (used to notify about reservation expiration).
    ORDER_SERVICE_URL: str = "http://order_service:8002"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
