import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    database_url: str
    gateway_url: str
    gateway_timeout_seconds: float


def load_settings() -> Settings:
    return Settings(
        database_url=os.environ.get(
            "DATABASE_URL", "postgresql+psycopg://monitor:monitor@localhost:5432/monitor"
        ),
        gateway_url=os.environ.get("GATEWAY_URL", "http://localhost:8081"),
        gateway_timeout_seconds=float(os.environ.get("GATEWAY_TIMEOUT_SECONDS", "3")),
    )
