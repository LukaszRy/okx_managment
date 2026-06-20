"""
Central application configuration.
All values are loaded from the .env file (see .env.example).
"""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    okx_api_key: str = ""
    okx_secret_key: str = ""
    okx_passphrase: str = ""
    okx_demo_mode: str = "0"  # "1" = demo trading, "0" = production
    okx_base_url: str = "https://www.okx.com"

    database_url: str = "postgresql://okx_user:[REDACTED]@postgres:5432/okx_tracker"

    sync_interval_seconds: int = 300

    cors_origins: str = "http://localhost:4200"

    database_echo: bool = False  # Enable SQLAlchemy logging to console (debug)

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def is_configured(self) -> bool:
        """Check if API keys are actually set (not placeholders)."""
        return bool(
            self.okx_api_key
            and self.okx_secret_key
            and self.okx_passphrase
            and "your_" not in self.okx_api_key
        )


settings = Settings()
