"""Настройки приложения: БД и JWT-параметры (читаются из .env)."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = (
        "postgresql+psycopg2://orm_user:orm123@localhost:5432/fastapi_jwt"
    )
    # Учебное значение по умолчанию; в рабочем проекте задаётся только в .env
    secret_key: str = "dev-only-change-me-put-64-random-hex-chars-in-env-file"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
SECRET_KEY = settings.secret_key
ALGORITHM = settings.algorithm
ACCESS_TOKEN_EXPIRE_MINUTES = settings.access_token_expire_minutes
REFRESH_TOKEN_EXPIRE_DAYS = settings.refresh_token_expire_days
