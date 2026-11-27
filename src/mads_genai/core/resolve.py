"""Determine which server and model a command should use.

Server order:
    argument -> ``MADS_SERVER`` -> saved default -> the only registered server
    -> interactive choice.

Model order:
    argument -> ``MADS_MODEL`` -> saved default (only if it belongs to the
    chosen server) -> the server's ``default_model`` -> interactive choice.
"""

from collections.abc import Callable
from typing import Any

from openai import OpenAI
from pydantic import BaseModel

from mads_genai.core.clients import get_client, list_models
from mads_genai.core.credentials import TokenStore
from mads_genai.core.errors import SelectionError
from mads_genai.core.servers import AppConfig, ServerConfig, get_server
from mads_genai.core.settings import Settings

Chooser = Callable[[str, list[str]], str | None]
"""Asks the user to pick one option; returns ``None`` if aborted."""


class Target(BaseModel):
    """Everything a command needs to talk to a model.

    Attributes:
        name: Name of the server.
        server: Connection data of the server.
        model: Model to use.
        token: API token, if one is stored.
    """

    name: str
    server: ServerConfig
    model: str
    token: str | None = None

    def client(self, **kwargs: Any) -> OpenAI:
        """Create an OpenAI client for this target.

        Args:
            **kwargs: Passed through to :func:`get_client`.

        Returns:
            A configured OpenAI client.
        """
        return get_client(self.server, self.token, **kwargs)


def resolve_target(
    server: str | None,
    model: str | None,
    *,
    config: AppConfig,
    store: TokenStore,
    settings: Settings,
    choose: Chooser | None = None,
) -> Target:
    """Resolve server and model following the documented order.

    Args:
        server: Server name given explicitly, e.g. via ``--server``.
        model: Model given explicitly, e.g. via ``--model``.
        config: Loaded server registry.
        store: Token storage.
        settings: Application settings (env overrides).
        choose: Interactive chooser. Without one, missing values raise.

    Returns:
        The resolved target.

    Raises:
        SelectionError: If server or model cannot be determined.
        ServerNotFoundError: If the chosen server is not registered.
        ServerUnavailableError: If the model list is needed but the server
            cannot be reached.
    """
    name = _resolve_server_name(server, config, settings, choose)
    server_config = get_server(config, name)
    token = store.get(name)
    model_name = _resolve_model(model, name, server_config, config, settings)
    if model_name is None:
        error = "Kein Modell gewählt. Nutze --model oder 'mads-genai use'."
        if choose is None:  # don't query the server just to fail afterwards
            raise SelectionError(error)
        model_name = _choose(
            choose,
            f"Modell auf {name!r} wählen:",
            list_models(server_config, token),
            error,
        )
    return Target(name=name, server=server_config, model=model_name, token=token)


def _resolve_server_name(
    server: str | None,
    config: AppConfig,
    settings: Settings,
    choose: Chooser | None,
) -> str:
    """Pick the server name; see the module docstring for the order."""
    if name := server or settings.server or config.defaults.server:
        return name
    names = sorted(config.servers)
    if len(names) == 1:
        return names[0]
    if not names:
        raise SelectionError(
            "Kein Server registriert. Lege einen an mit 'mads-genai server add'."
        )
    return _choose(
        choose,
        "Server wählen:",
        names,
        "Kein Server gewählt. Nutze --server oder 'mads-genai use'.",
    )


def _resolve_model(
    model: str | None,
    name: str,
    server: ServerConfig,
    config: AppConfig,
    settings: Settings,
) -> str | None:
    """Pick the model without asking; ``None`` if nothing is configured."""
    if model or settings.model:
        return model or settings.model
    if config.defaults.server == name and config.defaults.model:
        return config.defaults.model
    return server.default_model


def _choose(
    choose: Chooser | None, question: str, options: list[str], error: str
) -> str:
    """Ask via ``choose`` or raise ``SelectionError`` with ``error``."""
    if choose is None or not options:
        raise SelectionError(error)
    answer = choose(question, options)
    if answer is None:
        raise SelectionError(error)
    return answer
