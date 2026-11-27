"""Application settings."""

import os
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]

LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]


def _default_config_dir() -> Path:
    """Return the user config dir, respecting ``XDG_CONFIG_HOME``."""
    base = os.environ.get("XDG_CONFIG_HOME")
    return (Path(base) if base else Path.home() / ".config") / "mads-genai"


class Settings(BaseSettings):
    """Central configuration for mads_genai.

    Values are read from environment variables (prefixed with ``MADS_``)
    first, then from ``.env`` in the project root. Real env vars take
    precedence over the file.

    Attributes:
        log_level: Logging level for the application.
        log_file: Optional log file; relative paths resolve to the project root.
        config_dir: Directory holding the server registry and credentials.
        server: Server override (``MADS_SERVER``), beats the saved default.
        model: Model override (``MADS_MODEL``), beats the saved default.
    """

    model_config = SettingsConfigDict(
        env_prefix="MADS_",
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    log_level: LogLevel = "INFO"
    log_file: Path | None = None
    config_dir: Path = _default_config_dir()
    server: str | None = None
    model: str | None = None

    @property
    def config_file(self) -> Path:
        """Path to the TOML file with servers and defaults."""
        return self.config_dir / "config.toml"

    @property
    def credentials_file(self) -> Path:
        """Path to the fallback credentials file (used without keyring)."""
        return self.config_dir / "credentials.toml"


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance.

    Returns:
        The application settings, created once per process.
    """
    return Settings()
