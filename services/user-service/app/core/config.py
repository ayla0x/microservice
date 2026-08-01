# Project settings via Environment Variables.
#
# - DATABASE_URL: PostgreSQL connection
# - JWT_SECRET_KEY: JWT signing key (keep secure in production)
# - JWT_ALGORITHM: JWT algorithm
# - ACCESS_TOKEN_EXPIRE_MINUTES: token expiration duration (e.g., 30 minutes)

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Database connection string for PostgreSQL.
    DATABASE_URL: str

    # JWT settings (keep JWT_SECRET_KEY secure in production).
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    # If you use a .env file, this line helps load it.
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
