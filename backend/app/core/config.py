import json
from typing import List, Union
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    PROJECT_NAME: str = "e-Governance Assistance System"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api"
    ENVIRONMENT: str = "development"
    LOG_LEVEL: str = "INFO"

    # Security & Tokens
    SECRET_KEY: str = "supersecret-egov-jwt-signing-key-production-ready-2026"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 120
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Database URLs
    DATABASE_URL: str = "sqlite+aiosqlite:///./egov.db"
    SYNC_DATABASE_URL: str = "sqlite:///./egov.db"

    # CORS
    CORS_ORIGINS: Union[List[str], str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://localhost:8000",
    ]

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def assemble_cors_origins(cls, v: Union[str, List[str]]) -> List[str]:
        if isinstance(v, str) and not v.startswith("["):
            return [i.strip() for i in v.split(",") if i.strip()]
        elif isinstance(v, str) and v.startswith("["):
            try:
                parsed = json.loads(v)
                return [str(item).strip() for item in parsed if item]
            except Exception:
                return ["*"]
        elif isinstance(v, list):
            return v
        return ["*"]

    # AI Configuration
    OPENAI_API_KEY: str = ""
    OPENAI_BASE_URL: str = "https://api.openai.com/v1"
    OPENAI_MODEL: str = "gpt-4o-mini"
    AI_TIMEOUT_SECONDS: int = 15

    # Rate Limiting for Chatbot
    CHATBOT_RATE_LIMIT_PER_MINUTE: int = 30

    # Default Seed Admin & Citizen Credentials
    FIRST_SUPERUSER_EMAIL: str = "admin@egov.gov.in"
    FIRST_SUPERUSER_PASSWORD: str = "Admin@123"
    FIRST_CITIZEN_EMAIL: str = "citizen@egov.gov.in"
    FIRST_CITIZEN_PASSWORD: str = "Citizen@123"


settings = Settings()
