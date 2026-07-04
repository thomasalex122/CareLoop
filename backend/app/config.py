"""
CareLoop — Configuration
Reads all settings from .env via pydantic-settings.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file="../.env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Database
    database_url: str

    # Cognee Cloud
    cognee_api_key: str
    cognee_base_url: str

    # Ollama
    ollama_host: str = "http://localhost:11434"
    ollama_model: str = "llama3.2:latest"
    ollama_vision_model: str = "llava"

    # JWT
    jwt_secret: str
    jwt_algorithm: str = "HS256"
    jwt_expiry_hours: int = 24

    # Patient verification
    verify_field: str = "date_of_birth"  # or "phone_last4"
    verify_max_attempts: int = 3

    # App
    app_name: str = "CareLoop"
    clinic_name: str = "Demo Clinic"
    frontend_url: str = "http://localhost:3000"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
