import os
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path


def _secret(name: str) -> str | None:
    """From the file named by <name>_FILE, else the variable itself. Empty means none."""
    path = os.getenv(f"{name}_FILE")
    value = Path(path).read_text(encoding="utf-8") if path else os.getenv(name, "")
    return value.strip() or None


@dataclass(frozen=True)
class Settings:
    issuer: str
    audience: str
    daily_limit: int
    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_db: int = 0
    redis_password: str | None = field(default=None, repr=False)
    anthropic_api_key: str | None = field(default=None, repr=False)
    model: str = "claude-opus-5-5"
    provider: str = "claude"  # or "ollama", a local model for testing
    ollama_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.1:8b"
    enabled: bool = False  # off: the import API answers as if it didn't exist

    def __post_init__(self):
        # Never guess: the provider decides where a user's file is sent.
        if self.provider not in ("claude", "ollama"):
            raise ValueError(f"IMPORT_PROVIDER must be claude or ollama, not {self.provider!r}")

    @classmethod
    def from_env(cls) -> "Settings":
        server = os.getenv("KEYCLOAK_SERVER_URL", "https://keycloack.dfcubidesc.com")
        realm = os.getenv("KEYCLOAK_REALM_NAME", "habit-tracker")
        return cls(
            issuer=f"{server.rstrip('/')}/realms/{realm}",
            audience=os.getenv("KEYCLOAK_AUDIENCE", "account"),
            daily_limit=int(os.getenv("IMPORT_DAILY_LIMIT", "20")),
            redis_host=os.getenv("REDIS_HOST", "localhost"),
            redis_port=int(os.getenv("REDIS_PORT", "6379")),
            redis_db=int(os.getenv("REDIS_DB", "0")),
            redis_password=_secret("REDIS_PASSWORD"),
            anthropic_api_key=_secret("ANTHROPIC_API_KEY"),
            model=os.getenv("IMPORT_MODEL", "claude-opus-5-5"),
            provider=os.getenv("IMPORT_PROVIDER", "claude"),
            ollama_url=os.getenv("OLLAMA_URL", "http://localhost:11434"),
            ollama_model=os.getenv("OLLAMA_MODEL", "llama3.1:8b"),
            # Exactly "true", as the frontend reads its flag, so both agree.
            enabled=os.getenv("FILE_IMPORT_ENABLED") == "true",
        )


@lru_cache
def get_settings() -> Settings:
    return Settings.from_env()
