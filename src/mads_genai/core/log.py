"""Logging configuration."""

import logging.config

from mads_genai.core.settings import PROJECT_ROOT, Settings, get_settings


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
