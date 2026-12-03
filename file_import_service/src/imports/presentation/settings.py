import os
from dataclasses import dataclass
from functools import lru_cache


@dataclass(frozen=True)
class Settings:
    issuer: str
    audience: str
    daily_limit: int

    @classmethod
    def from_env(cls) -> "Settings":
        server = os.getenv("KEYCLOAK_SERVER_URL", "https://keycloack.dfcubidesc.com")
        realm = os.getenv("KEYCLOAK_REALM_NAME", "habit-tracker")
        return cls(
            issuer=f"{server.rstrip('/')}/realms/{realm}",
            audience=os.getenv("KEYCLOAK_AUDIENCE", "account"),
            daily_limit=int(os.getenv("IMPORT_DAILY_LIMIT", "20")),
        )


@lru_cache
def get_settings() -> Settings:
    return Settings.from_env()
