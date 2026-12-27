import json
import secrets
from typing import List, Optional, Union
from urllib.parse import urlparse
from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_INSECURE_SECRET_MARKERS = (
    "supersecret",
    "replace-this",
    "change_me",
    "dev-only",
    "secret",
)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    PROJECT_NAME: str = "e-Governance Assistance System"
    VERSION: str = "2.0.0"
    API_V1_STR: str = "/api"
    ENVIRONMENT: str = "development"
    LOG_LEVEL: str = "INFO"

    # Security & Tokens
    SECRET_KEY: str = ""
    ALGORITHM: str = "HS256"
    JWT_ISSUER: str = "egov-assistance-api"
    JWT_AUDIENCE: str = "egov-assistance-clients"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Database URLs (PostgreSQL / Supabase primary; never uses localhost in production)
    DATABASE_URL: str = ""
    SYNC_DATABASE_URL: str = ""
    DB_SSL_MODE: str = "auto"  # auto | disable | prefer | require
    DB_STATEMENT_CACHE_SIZE: Optional[int] = None
    DB_POOL_SIZE: int = 10
    DB_MAX_OVERFLOW: int = 20
    DB_POOL_RECYCLE: int = 1800

    # Schema & Seeding controls (production uses Alembic migrations)
    AUTO_INIT_DB: bool = False
    SEED_ON_STARTUP: bool = False

    # Supabase Auth integration
    SUPABASE_URL: str = ""
    SUPABASE_ANON_KEY: str = ""
    SUPABASE_SERVICE_ROLE_KEY: str = ""
    SUPABASE_JWT_SECRET: str = ""
    SUPABASE_JWKS_URL: str = ""
    SUPABASE_JWT_AUDIENCE: str = "authenticated"

    # CORS & Proxy (explicitly set in production; dev defaults applied in validator)
    CORS_ORIGINS: Union[List[str], str] = []
    TRUST_PROXY_HEADERS: bool = False

    # Multi-Provider AI Configuration (Gemini Key 1 Primary -> Gemini Key 2 Secondary -> Grok Fallback)
    GEMINI_API_KEY_1: str = ""
    GEMINI_API_KEY_2: str = ""
    GEMINI_BASE_URL: str = "https://generativelanguage.googleapis.com/v1beta"
    GEMINI_MODEL: str = "gemini-3.8-flash"

    GROK_API_KEY: str = ""
    GROK_BASE_URL: str = "https://api.x.ai/v1"
    GROK_MODEL: str = "grok-4.3"

    # Bounded AI execution timeouts:
    # - 3s connect timeout fails dead hosts fast
    # - 7s max per provider slot prevents one hung slot from consuming the chain
    # - 16s hard total deadline bounds all 3 sequential slots (gemini_primary -> gemini_secondary -> grok)
    # - 30s slot cooldown avoids repeated long waits while an upstream provider/key is unavailable
    AI_CONNECT_TIMEOUT_SECONDS: float = 3.0
    AI_TIMEOUT_SECONDS: float = 7.0
    AI_TOTAL_DEADLINE_SECONDS: float = 16.0
    AI_SLOT_COOLDOWN_SECONDS: float = 30.0

    # Rate Limiting
    AUTH_RATE_LIMIT_PER_MINUTE: int = 10
    CHATBOT_RATE_LIMIT_PER_MINUTE: int = 30

    # Development-only seed credentials (ignored unless explicitly running seed script)
    FIRST_SUPERUSER_EMAIL: str = "admin@egov.gov.in"
    FIRST_SUPERUSER_PASSWORD: str = "Admin@123"
    FIRST_CITIZEN_EMAIL: str = "citizen@egov.gov.in"
    FIRST_CITIZEN_PASSWORD: str = "Citizen@123"

    @field_validator("GEMINI_MODEL")
    @classmethod
    def validate_gemini_model(cls, v: str) -> str:
        model = (v or "").strip()
        if model.startswith("models/"):
            model = model[len("models/"):]
        if not model or not (model.startswith("gemini-") or model.startswith("gemma-")):
            raise ValueError("GEMINI_MODEL must be a valid Gemini model identifier.")
        deprecated = {"gemini-1.0-pro", "gemini-1.5-flash", "gemini-1.5-pro", "gemini-2.0-flash"}
        if model.lower() in deprecated:
            raise ValueError(f"GEMINI_MODEL '{model}' is deprecated/shut down; use a currently supported Gemini model.")
        return model

    @field_validator("GROK_MODEL")
    @classmethod
    def validate_grok_model(cls, v: str) -> str:
        model = (v or "").strip()
        if not model or not model.startswith("grok-"):
            raise ValueError("GROK_MODEL must be a valid xAI Grok model identifier.")
        if model.lower() in {"grok-beta", "grok-1"}:
            raise ValueError(f"GROK_MODEL '{model}' is deprecated; use a currently supported Grok model.")
        return model

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def assemble_cors_origins(cls, v: Union[str, List[str]]) -> List[str]:
        if isinstance(v, str):
            raw = v.strip()
            if not raw:
                return []
            if raw.startswith("["):
                try:
                    parsed = json.loads(raw)
                except json.JSONDecodeError as exc:
                    raise ValueError("CORS_ORIGINS contains invalid JSON.") from exc
                if not isinstance(parsed, list):
                    raise ValueError("CORS_ORIGINS JSON must be a list of origin strings.")
                items = [str(item).strip() for item in parsed if str(item).strip()]
            else:
                items = [item.strip() for item in raw.split(",") if item.strip()]
        elif isinstance(v, list):
            items = [str(item).strip() for item in v if str(item).strip()]
        else:
            raise ValueError("CORS_ORIGINS must be a list or comma-separated/JSON string.")

        validated: List[str] = []
        for origin in items:
            if origin == "*":
                raise ValueError("Wildcard '*' in CORS_ORIGINS is forbidden when credentials are enabled.")
            normalized = origin.rstrip("/")
            parsed_url = urlparse(normalized)
            if parsed_url.scheme not in ("http", "https") or not parsed_url.netloc:
                raise ValueError(f"Invalid origin in CORS_ORIGINS: '{origin}'.")
            if parsed_url.path or parsed_url.query or parsed_url.fragment:
                raise ValueError(f"Origin in CORS_ORIGINS must not include path or query: '{origin}'.")
            validated.append(normalized)
        return validated

    @property
    def effective_sync_database_url(self) -> str:
        if self.SYNC_DATABASE_URL:
            return self.SYNC_DATABASE_URL
        url = self.DATABASE_URL
        if url.startswith("postgresql+asyncpg://"):
            return url.replace("postgresql+asyncpg://", "postgresql+psycopg2://", 1)
        if url.startswith("sqlite+aiosqlite://"):
            return url.replace("sqlite+aiosqlite://", "sqlite://", 1)
        return url

    @property
    def effective_supabase_jwks_url(self) -> str:
        if self.SUPABASE_JWKS_URL:
            return self.SUPABASE_JWKS_URL
        if self.SUPABASE_URL:
            return f"{self.SUPABASE_URL.rstrip('/')}/auth/v1/.well-known/jwks.json"
        return ""

    @property
    def effective_supabase_issuer(self) -> str:
        if self.SUPABASE_URL:
            return f"{self.SUPABASE_URL.rstrip('/')}/auth/v1"
        return ""

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT.lower() == "production"

    @property
    def is_supabase_configured(self) -> bool:
        return bool(self.SUPABASE_URL and (self.SUPABASE_JWKS_URL or self.SUPABASE_JWT_SECRET or self.SUPABASE_URL))

    @model_validator(mode="after")
    def validate_runtime_security(self) -> "Settings":
        if self.is_production:
            if not self.SECRET_KEY or len(self.SECRET_KEY) < 32:
                raise ValueError("Production SECRET_KEY must be set and at least 32 characters long.")
            lowered_key = self.SECRET_KEY.lower()
            if any(marker in lowered_key for marker in _INSECURE_SECRET_MARKERS):
                raise ValueError("Production SECRET_KEY must not use a default or placeholder value.")
            if not self.DATABASE_URL or self.DATABASE_URL.startswith("sqlite"):
                raise ValueError(
                    "Production DATABASE_URL must configure Supabase PostgreSQL (SQLite is forbidden)."
                )
            if "localhost" in self.DATABASE_URL.lower() or "127.0.0.1" in self.DATABASE_URL:
                raise ValueError("Production DATABASE_URL must not point to localhost or 127.0.0.1.")
            if not self.CORS_ORIGINS or "*" in self.CORS_ORIGINS:
                raise ValueError("Wildcard or empty CORS_ORIGINS is forbidden in production.")
            if any(
                urlparse(origin).hostname in ("localhost", "127.0.0.1", "0.0.0.0")
                for origin in self.CORS_ORIGINS
            ):
                raise ValueError("Production CORS_ORIGINS must not allow localhost or loopback origins.")
            if self.AUTO_INIT_DB or self.SEED_ON_STARTUP:
                raise ValueError("AUTO_INIT_DB and SEED_ON_STARTUP must be disabled in production (use Alembic).")
        else:
            if not self.SECRET_KEY:
                # Ephemeral process-local secret for unconfigured dev/test environments
                self.SECRET_KEY = secrets.token_urlsafe(48)
            if not self.DATABASE_URL:
                self.DATABASE_URL = "postgresql+asyncpg://postgres:postgres@localhost:5432/egov_db"
            if not self.CORS_ORIGINS:
                self.CORS_ORIGINS = [
                    "http://localhost:5173",
                    "http://127.0.0.1:5173",
                ]

        return self


settings = Settings()
