import re
from decimal import Decimal
from pathlib import Path
from typing import Annotated, Literal
from urllib.parse import urlsplit

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

AITUNNEL_URL = "https://api.aitunnel.ru/v1"
PositiveRate = Annotated[Decimal, Field(gt=0, le=1_000_000, allow_inf_nan=False)]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(extra="ignore", secrets_dir=None)

    environment: Literal["production", "development", "test"] = "production"
    site_origin: str = "https://lyaskovsky.ru"
    contact_enabled: bool = False
    privacy_published: bool = False
    trust_proxy_headers: bool = False
    smtp_host: str = ""
    smtp_port: int = Field(587, ge=1, le=65535)
    smtp_user: str = ""
    smtp_password: SecretStr = SecretStr("")
    smtp_from: str = ""
    contact_to: str = ""

    ai_enabled: bool = False
    ai_provider: Literal["aitunnel"] = "aitunnel"
    aitunnel_api_key: SecretStr = SecretStr("")
    aitunnel_base_url: Literal["https://api.aitunnel.ru/v1"] = AITUNNEL_URL
    aitunnel_chat_model: str = Field("gpt-4o-mini", pattern=r"^[a-zA-Z0-9][a-zA-Z0-9._-]{0,80}$")
    aitunnel_brief_model: str = Field("gpt-4.1-mini", pattern=r"^[a-zA-Z0-9][a-zA-Z0-9._-]{0,80}$")
    aitunnel_allowed_providers: str = ""
    ai_max_input_chars: int = Field(2500, ge=1, le=5000)
    ai_max_context_tokens: int = Field(6000, ge=256, le=32000)
    ai_max_output_tokens: int = Field(500, ge=1, le=4000)
    ai_brief_max_output_tokens: int = Field(1500, ge=1, le=8000)
    ai_session_ttl_seconds: int = Field(1800, ge=1, le=86400)
    ai_max_sessions: int = Field(100, ge=1, le=1000)
    ai_max_history_messages: int = Field(12, ge=2, le=40, multiple_of=2)
    ai_max_concurrent_generations: int = Field(3, ge=1, le=8)
    ai_rate_limit_per_minute: int = Field(6, ge=1, le=60)
    ai_briefs_per_session: int = Field(2, ge=1, le=10)
    ai_daily_budget_rub: Decimal = Field(Decimal("30"), ge=0, le=100000, allow_inf_nan=False)
    ai_timeout_seconds: float = Field(60, gt=0, le=120, allow_inf_nan=False)
    ai_mock_enabled: bool = False
    ai_chat_input_rub_per_million: PositiveRate = Decimal("30")
    ai_chat_output_rub_per_million: PositiveRate = Decimal("120")
    ai_brief_input_rub_per_million: PositiveRate = Decimal("80")
    ai_brief_output_rub_per_million: PositiveRate = Decimal("320")
    ai_cost_db: Path = Path("state/ai-cost.sqlite3")

    @field_validator("site_origin")
    @classmethod
    def validate_origin(cls, value):
        url = urlsplit(value.rstrip("/"))
        if (
            url.scheme not in {"https", "http"} or not url.hostname
            or url.username or url.password or url.path or url.query or url.fragment
        ):
            raise ValueError("SITE_ORIGIN must be a single origin")
        _ = url.port  # Reject invalid explicit ports.
        return url.geturl()

    @field_validator("aitunnel_chat_model", "aitunnel_brief_model")
    @classmethod
    def reject_auto(cls, value):
        if value.lower() in {"auto", "default"}:
            raise ValueError("configure an explicit model")
        return value

    @field_validator("aitunnel_allowed_providers")
    @classmethod
    def validate_providers(cls, value):
        slugs = [slug.strip() for slug in value.split(",")] if value.strip() else []
        if len(slugs) > 20 or any(not re.fullmatch(r"[a-z0-9][a-z0-9./_-]{0,79}", slug) for slug in slugs):
            raise ValueError("expected documented provider slugs, separated by commas")
        return ",".join(dict.fromkeys(slugs))

    @property
    def valid_origin(self):
        return self.site_origin.startswith("https://") or (
            self.environment != "production"
            and urlsplit(self.site_origin).hostname in {"localhost", "127.0.0.1", "::1"}
        )

    @property
    def mock(self):
        return self.environment != "production" and self.ai_mock_enabled

    @property
    def ai_configured(self):
        context_ok = self.ai_max_output_tokens < self.ai_max_context_tokens
        return self.valid_origin and context_ok and (
            self.mock or (
                not self.ai_mock_enabled
                and bool(self.aitunnel_api_key.get_secret_value().strip())
                and bool(self.aitunnel_allowed_providers)
            )
        )


def load_settings():
    from pydantic import ValidationError

    try:
        secrets = "/run/secrets" if Path("/run/secrets").is_dir() else None
        return Settings(_env_file=".env", _env_file_encoding="utf-8", _secrets_dir=secrets)
    except ValidationError as error:
        # Never put invalid values, including secrets, into Uvicorn logs.
        fields = ", ".join(str(item["loc"][0]) for item in error.errors(include_input=False))
        raise RuntimeError(f"Invalid server settings: {fields}") from None
