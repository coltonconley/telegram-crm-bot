import json
from typing import Annotated, List, Optional

from pydantic import field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

PLACEHOLDERS = ("change", "your", "secret-key", "placeholder", "example")


class Settings(BaseSettings):
    """Read from the environment first, then from .env in this folder or the one above it."""

    # An empty value in .env means "not set".
    model_config = SettingsConfigDict(env_file=("../.env", ".env"), env_ignore_empty=True, extra="ignore")

    API_PREFIX: str = "/api/v1"
    PROJECT_NAME: str = "Telegram CRM"

    # Signs logins and protects the stored Telegram session. There is no default on purpose.
    SECRET_KEY: str
    # A Fernet key for the Telegram session. Without one it is derived from SECRET_KEY.
    SESSION_ENCRYPTION_KEY: Optional[str] = None
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7
    # The first account can always be created. After that only when this is on.
    ALLOW_REGISTRATION: bool = False

    CORS_ORIGINS: Annotated[List[str], NoDecode] = ["http://localhost:3000"]
    DATABASE_URL: str = "sqlite:///./app.db"

    TELEGRAM_API_ID: Optional[int] = None
    TELEGRAM_API_HASH: Optional[str] = None

    ML_MODEL_PATH: str = "./ml_models"

    AI_PROVIDER: str = "openai"  # openai or anthropic
    OPENAI_API_KEY: Optional[str] = None
    OPENAI_MODEL: str = "gpt-4o-mini"
    ANTHROPIC_API_KEY: Optional[str] = None
    ANTHROPIC_MODEL: str = "claude-haiku-5-5"

    @field_validator("SECRET_KEY")
    @classmethod
    def real_secret(cls, v: str) -> str:
        if len(v) < 32 or any(word in v.lower() for word in PLACEHOLDERS):
            raise ValueError("Set SECRET_KEY in .env to a random value: openssl rand -hex 32")
        return v

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def split_origins(cls, v):
        """A JSON list or a comma separated line."""
        if not isinstance(v, str):
            return v
        items = json.loads(v) if v.strip().startswith("[") else v.split(",")
        return [str(item).strip().rstrip("/") for item in items if str(item).strip()]

    @field_validator("DATABASE_URL")
    @classmethod
    def driver(cls, v: str) -> str:
        """Hosts write postgres:// or postgresql://. SQLAlchemy wants to know the driver too."""
        name, found, rest = v.partition("://")
        return f"postgresql+psycopg://{rest}" if found and name in ("postgres", "postgresql") else v


settings = Settings()
