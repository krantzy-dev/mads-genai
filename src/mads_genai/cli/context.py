"""Shared state that every CLI command needs."""

from dataclasses import dataclass

from mads_genai.core.credentials import TokenStore
from mads_genai.core.servers import AppConfig, load_config, save_config
from mads_genai.core.settings import Settings, get_settings


@dataclass
class Context:
    """Settings, server registry and token storage of one CLI call.

    Attributes:
        settings: Application settings.
        config: Loaded server registry.
        store: Token storage.
    """

    settings: Settings
    config: AppConfig
    store: TokenStore

    def save(self) -> None:
        """Write the (modified) server registry back to ``config.toml``."""
        save_config(self.config, self.settings.config_file)


def load_context() -> Context:
    """Load settings, server registry and token storage.

    Returns:
        The context for the current CLI call.
    """
    settings = get_settings()
    return Context(
        settings=settings,
        config=load_config(settings.config_file),
        store=TokenStore(settings.credentials_file),
    )
