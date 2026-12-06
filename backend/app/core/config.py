"""Application configuration.

Loads settings from environment variables / .env file using pydantic-settings.
Do not put secrets in code — everything sensitive comes from the environment.
"""

from functools import lru_cache
from urllib.parse import urlsplit, urlunsplit

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central application settings.

    All values are read from environment variables (or a local .env file).
    """

    app_name: str = "OccasionCart API"
    app_env: str = "development"
    api_v1_prefix: str = "/api/v1"

    database_url: str | None = None

    frontend_url: str = "http://localhost:3000"

    razorpay_key_id: str | None = None
    razorpay_key_secret: str | None = None
        # --- AI Growth Worker -------------------------------------------------
    # Shared secret for /growth/* routes (header: X-Merchant-Key). If unset,
    # access is allowed ONLY when app_env == "development".
    growth_api_key: str | None = None
    # Deterministic eligibility thresholds.
    growth_abandoned_min_hours: int = 24
    growth_inactive_days: int = 60
    growth_followup_cooldown_days: int = 7
    growth_max_attempts: int = 3
    # Probability (0..1) that the SIMULATED messaging tool fails a send.
    growth_sim_failure_rate: float = 0.0
    # LLM models (init_chat_model format, e.g. "google_genai:<model>").
    # Empty = labelled FALLBACK_TEMPLATE mode.
    growth_llm_primary: str | None = None
    growth_llm_secondary: str | None = None
    # Seconds before an LLM call is abandoned and the next generator is tried.
    growth_llm_timeout_seconds: float = 20.0
    # Days after a send during which a purchase is attributed to the message.
    growth_attribution_window_days: int = 7
    # Target conversion rate for the Definition of Done (an ASSUMPTION to
    # validate with real merchants, not a measured benchmark).
    growth_target_conversion_rate: float = 0.10
    # On API startup: recover interrupted sends and finish RUNNING runs.
    growth_recover_on_startup: bool = True

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @field_validator("database_url")
    @classmethod
    def normalize_database_url(cls, value: str | None) -> str | None:
        """Normalize a plain `postgresql://` URL to use the psycopg driver.

        Supabase (and most providers) hand out connection strings that start
        with `postgresql://`. SQLAlchemy needs an explicit driver dialect to
        use psycopg 3, so we rewrite the scheme to `postgresql+psycopg://`.
        URLs that already specify a driver (e.g. `postgresql+psycopg://`)
        are left untouched.
        """
        if not value:
            return value

        value = value.strip()
        if not value:
            return None

        if value.startswith("postgresql://"):
            value = "postgresql+psycopg://" + value[len("postgresql://") :]

        return value

    @property
    def masked_database_url(self) -> str | None:
        """A safe, credential-free version of database_url for logging.

        Returns something like 'postgresql+psycopg://***@host:port/dbname'
        — never the username, password, or full connection string.
        """
        if not self.database_url:
            return None

        parts = urlsplit(self.database_url)
        netloc = parts.hostname or ""
        if parts.port:
            netloc = f"{netloc}:{parts.port}"
        masked_netloc = f"***@{netloc}" if netloc else "***"

        return urlunsplit((parts.scheme, masked_netloc, parts.path, "", ""))


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance.

    Using lru_cache means the .env file is only parsed once per process.
    """
    return Settings()