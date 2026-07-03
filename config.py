"""
Centralized application configuration loaded from environment variables / .env file.
"""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # WhatsApp Cloud API
    whatsapp_phone_number_id: str = "REPLACE_ME"
    whatsapp_access_token: str = "REPLACE_ME"
    whatsapp_webhook_verify_token: str = "my_secret_token_123"
    whatsapp_api_version: str = "v20.0"

    # Database
    database_url: str = "sqlite:///./whatsapp_mcp.db"

    # Server
    host: str = "0.0.0.0"
    port: int = 8000
    log_level: str = "INFO"

    @property
    def graph_api_base_url(self) -> str:
        return f"https://graph.facebook.com/{self.whatsapp_api_version}"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """Cached settings accessor so we only parse the .env file once."""
    return Settings()
