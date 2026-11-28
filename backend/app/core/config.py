from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import field_validator
from typing import Any
import json

DEFAULT_CORS_ORIGINS = [
    "http://localhost:5173", "http://127.0.0.1:5173",
    "http://localhost:5174", "http://127.0.0.1:5174",
]

class Settings(BaseSettings):
    app_name: str = "Bookstore Library System API"
    app_env: str = "development"
    app_debug: bool = True
    api_prefix: str = "/api/v1"
    secret_key: str = "change-this-secret"
    database_url: str = "sqlite:///./data/bookstore.db"
    cors_origins: Any = DEFAULT_CORS_ORIGINS.copy()
    demo_mode: bool = True
    access_token_expire_minutes: int = 60 * 24
    demo_admin_email: str = "admin@bookstore.local"
    demo_admin_password: str = "Admin123!"
    demo_manager_email: str = "manager@bookstore.local"
    demo_manager_password: str = "Manager123!"
    demo_customer_email: str = "reader@bookstore.local"
    demo_customer_password: str = "Reader123!"
    demo_courier_email: str = "courier@bookstore.local"
    demo_courier_password: str = "Courier123!"
    # AI book studio providers (keys are set in backend/.env, never in frontend)
    book_ai_enabled: bool = True
    literouter_api_key: str = ""
    literouter_text_base_url: str = "https://api.literouter.com/v1"
    literouter_text_model: str = "deepseek-flash:free"
    openrouter_api_key: str = ""
    openrouter_image_base_url: str = "https://openrouter.ai/api/v1"
    openrouter_image_model: str = "recraft/recraft-v4.1-flash-v2:free"
    book_ai_timeout_seconds: int = 180
    osrm_base_url: str = "https://router.project-osrm.org"
    osrm_timeout_seconds: float = 3.5
    firebase_service_account_path: str = ""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_origins(cls, value):
        """Accept JSON arrays, comma-separated values, or empty env values safely."""
        if value is None:
            return DEFAULT_CORS_ORIGINS.copy()
        if isinstance(value, str):
            raw = value.strip()
            if not raw or raw.lower() in {"none", "null"}:
                return DEFAULT_CORS_ORIGINS.copy()
            if raw.startswith("["):
                try:
                    parsed = json.loads(raw)
                except json.JSONDecodeError:
                    # Fall back to comma-separated parsing for malformed JSON-like values.
                    parsed = raw.strip("[]")
                if isinstance(parsed, list):
                    origins = [str(origin).strip() for origin in parsed if str(origin).strip()]
                    return list(dict.fromkeys(origins + DEFAULT_CORS_ORIGINS))
                if isinstance(parsed, str):
                    raw = parsed
            return list(dict.fromkeys([origin.strip().strip('"').strip("'") for origin in raw.split(",") if origin.strip()] + DEFAULT_CORS_ORIGINS))
        if isinstance(value, (list, tuple)):
            return list(dict.fromkeys([str(origin).strip() for origin in value if str(origin).strip()] + DEFAULT_CORS_ORIGINS))
        return DEFAULT_CORS_ORIGINS.copy()

settings = Settings()
