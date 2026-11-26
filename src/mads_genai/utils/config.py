"""Application settings and logging configuration."""

import logging
import logging.config
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]

LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]


class Settings(BaseSettings):
    """Central configuration for mads_genai.

    Values are read from environment variables first, then from ``.env``
    in the project root. Real env vars take precedence over the file.

    Attributes:
        model_name: Name of the language model to use.
        ollama_base_url: Base URL of the local model server.
        hf_token: Optional Hugging Face token.
        log_level: Logging level for the application.
    """

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    model_name: str = "llama3.2"
    lmstudio_base_url: str = "http://localhost:1234"
    model_name: SecretStr | None = None
    log_level: str = "INFO"
    log_file: Path | None = None


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance.

    Returns:
        The application settings, created once per process.
    """
    return Settings()


def setup_logging(settings: Settings | None = None) -> None:
    """Configure logging for the application.

    Logs to stderr and, if ``settings.log_file`` is set, also to a rotating
    file. Third-party loggers stay at WARNING to reduce noise.

    Args:
        settings: Settings to use. Defaults to ``get_settings()``.
    """
    settings = settings or get_settings()

    handlers: dict[str, dict] = {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "default",
            "stream": "ext://sys.stderr",
        },
    }

    if settings.log_file is not None:
        log_path = settings.log_file
        if not log_path.is_absolute():
            log_path = PROJECT_ROOT / log_path
        log_path.parent.mkdir(parents=True, exist_ok=True)
        handlers["file"] = {
            "class": "logging.handlers.RotatingFileHandler",
            "formatter": "default",
            "filename": str(log_path),
            "maxBytes": 5 * 1024 * 1024,
            "backupCount": 3,
            "encoding": "utf-8",
        }

    logging.config.dictConfig(
        {
            "version": 1,
            "disable_existing_loggers": False,
            "formatters": {
                "default": {
                    "format": "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
                    "datefmt": "%Y-%m-%d %H:%M:%S",
                },
            },
            "handlers": handlers,
            "root": {"level": "WARNING", "handlers": list(handlers)},
            "loggers": {
                "mads_genai": {"level": settings.log_level},
            },
        }
    )
