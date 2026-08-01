from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    database_url: str = (
        "postgresql+psycopg://noc_app:noc_app_password@postgres:5432/noclab"
    )
    redis_url: str = "redis://redis:6379/0"
    jwt_secret: str = "local-development-secret-change-me"
    jwt_algorithm: str = "HS256"
    jwt_expiration_minutes: int = 60
    lab_admin_key: str = "local-lab-admin-key"
    seed_value: int = 20260731


@lru_cache
def get_settings() -> Settings:
    return Settings()
