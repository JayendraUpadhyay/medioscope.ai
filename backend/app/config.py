"""Environment-backed application settings."""

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


def _as_bool(value: str | None, default: bool = False) -> bool:
    """Convert a common environment boolean representation."""
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    """Expose validated, environment-derived runtime configuration."""

    tinyfish_api_key: str = os.getenv("TINYFISH_API_KEY", "")
    tinyfish_base_url: str = os.getenv("TINYFISH_BASE_URL", "")
    tinyfish_timeout: float = float(os.getenv("TINYFISH_TIMEOUT", "90"))
    llm_api_key: str = os.getenv("LLM_API_KEY", "")
    llm_base_url: str = os.getenv("LLM_BASE_URL", "")
    llm_model: str = os.getenv("LLM_MODEL", "")
    max_sites: int = int(os.getenv("MAX_SITES", "4"))
    mock_mode: bool = _as_bool(os.getenv("MOCK_MODE"), False)


settings = Settings()
