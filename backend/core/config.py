import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class AppConfig:
    """Единая неизменяемая конфигурация приложения (SRP)."""

    base_dir: Path
    database_url: str
    secret_key: str
    token_ttl_seconds: int
    show_demo_hints: bool
    currency_code: str
    llm_api_key: str
    llm_base_url: str
    llm_model: str

    @classmethod
    def from_env(cls) -> "AppConfig":
        base_dir = Path(__file__).resolve().parent.parent.parent
        return cls(
            base_dir=base_dir,
            database_url=os.getenv(
                "DATABASE_URL",
                "postgresql://hotelflow:hotelflow_secret@localhost:5432/hotelflow",
            ),
            secret_key=os.getenv("APP_SECRET_KEY", "hotelflow-dev-secret-key"),
            token_ttl_seconds=int(os.getenv("TOKEN_TTL_SECONDS", "43200")),
            show_demo_hints=os.getenv("SHOW_DEMO_HINTS", "true").lower() in ("1", "true", "yes"),
            currency_code=os.getenv("CURRENCY_CODE", "RUB"),
            llm_api_key=os.getenv("LLM_API_KEY", "").strip(),
            llm_base_url=os.getenv("LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/"),
            llm_model=os.getenv("LLM_MODEL", "gpt-4o-mini"),
        )