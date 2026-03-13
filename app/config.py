from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Telegram
    telegram_bot_token: str
    telegram_webhook_secret: str
    telegram_webhook_url: str

    # Database
    database_url: str

    # Redis
    redis_url: str = "redis://redis:6379/0"

    # AI APIs (primary + fallback) — set in .env
    ai_primary_url: str = ""
    ai_fallback_url: str = ""
    ai_health_check_interval: int = 300  # seconds

    # AI token limits per day per business
    ai_free_daily_tokens: int = 1000
    ai_basic_daily_tokens: int = 10000
    ai_pro_daily_tokens: int = 100000

    # Admin (unlimited AI, comma-separated in env e.g. 123,456)
    admin_telegram_ids: list[int] = []

    @field_validator("admin_telegram_ids", mode="before")
    @classmethod
    def parse_admin_ids(cls, v):
        if isinstance(v, str) and not v.strip():
            return []
        if isinstance(v, str):
            return [int(x.strip()) for x in v.split(",") if x.strip()]
        return v

    # Security
    secret_key: str
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 1440  # 24 hours

    # Payment providers (optional)
    payme_merchant_id: str = ""
    payme_key: str = ""
    click_service_id: str = ""
    click_merchant_id: str = ""
    click_secret_key: str = ""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
