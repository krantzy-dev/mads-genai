"""Registry of model servers and default selection, stored as TOML.

The functions operating on :class:`AppConfig` are pure (no file access), so
callers follow the pattern *load -> modify -> save*.
"""

import re
import tomllib
from pathlib import Path
from typing import Any, Literal

import tomli_w
from pydantic import BaseModel, Field, HttpUrl

from mads_genai.core.errors import (
    InvalidServerNameError,
    ServerExistsError,
    ServerNotFoundError,
)

ServerKind = Literal["lmstudio", "ollama", "vllm", "openai"]

_NAME_PATTERN = re.compile(r"^[a-z0-9][a-z0-9_-]*$")


class ServerConfig(BaseModel):
    """Connection data of a single server (without secrets).

    Attributes:
        kind: Type of server software, e.g. ``lmstudio`` or ``ollama``.
        url: Base URL of the OpenAI-compatible API, e.g.
            ``http://localhost:1234/v1``.
        default_model: Model used when none is given explicitly.
    """

    kind: ServerKind
    url: HttpUrl
    default_model: str | None = None


class Defaults(BaseModel):
    """Globally selected server and model.

    Attributes:
        server: Name of the default server.
        model: Name of the default model.
    """

    server: str | None = None
    model: str | None = None


class AppConfig(BaseModel):
    """Content of ``config.toml``.

    Attributes:
        defaults: Globally selected server and model.
        servers: Registered servers, keyed by name.
    """

    defaults: Defaults = Field(default_factory=Defaults)
    servers: dict[str, ServerConfig] = Field(default_factory=dict)


def load_config(path: Path) -> AppConfig:
    """Load the configuration from a TOML file.

    Args:
        path: Path to ``config.toml``.

    Returns:
        The parsed configuration, empty if the file does not exist.
    """
    if not path.exists():
        return AppConfig()
    with path.open("rb") as f:
        return AppConfig.model_validate(tomllib.load(f))


def save_config(config: AppConfig, path: Path) -> None:
    """Write the configuration atomically to a TOML file.

    The content is written to a temporary file first and then renamed, so an
    interrupted write never leaves a half-written config behind.

    Args:
        config: Configuration to save.
        path: Path to ``config.toml``.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("wb") as f:
        tomli_w.dump(config.model_dump(mode="json", exclude_none=True), f)
    tmp.replace(path)


def validate_name(name: str) -> str:
    """Check that a server name only uses supported characters.

    Allowed are lowercase letters, digits, ``-`` and ``_``, starting with a
    letter or digit. The name is used as TOML key, keyring entry and part of an
    environment variable name.

    Args:
        name: Server name to check.

    Returns:
        The unchanged name.

    Raises:
        InvalidServerNameError: If the name is not allowed.
    """
    if not _NAME_PATTERN.match(name):
        raise InvalidServerNameError(
            f"Ungültiger Servername {name!r}: erlaubt sind a-z, 0-9, '-' und '_'."
        )
    return name


def get_server(config: AppConfig, name: str) -> ServerConfig:
    """Return a registered server.

    Args:
        config: Configuration to read from.
        name: Server name.

    Returns:
        The server configuration.

    Raises:
        ServerNotFoundError: If no server with this name exists.
    """
    try:
        return config.servers[name]
    except KeyError:
        raise ServerNotFoundError(f"Server {name!r} ist nicht registriert.") from None


def add_server(config: AppConfig, name: str, server: ServerConfig) -> None:
    """Register a new server.

    Args:
        config: Configuration to modify in place.
        name: Name of the new server.
        server: Connection data.

    Raises:
        InvalidServerNameError: If the name is not allowed.
        ServerExistsError: If the name is already taken.
    """
    validate_name(name)
    if name in config.servers:
        raise ServerExistsError(f"Server {name!r} existiert bereits.")
    config.servers[name] = server


def update_server(config: AppConfig, name: str, **changes: Any) -> ServerConfig:
    """Change fields of a registered server.

    The result is validated again, so e.g. an invalid URL is rejected.

    Args:
        config: Configuration to modify in place.
        name: Server name.
        **changes: Fields of :class:`ServerConfig` to overwrite.

    Returns:
        The updated server configuration.

    Raises:
        ServerNotFoundError: If no server with this name exists.
    """
    current = get_server(config, name)
    updated = ServerConfig.model_validate({**current.model_dump(), **changes})
    config.servers[name] = updated
    return updated


def remove_server(config: AppConfig, name: str) -> None:
    """Remove a server and reset defaults that point to it.

    Args:
        config: Configuration to modify in place.
        name: Server name.

    Raises:
        ServerNotFoundError: If no server with this name exists.
    """
    get_server(config, name)
    del config.servers[name]
    if config.defaults.server == name:
        config.defaults = Defaults()


def set_defaults(config: AppConfig, server: str, model: str | None = None) -> None:
    """Set the default server and optionally the default model.

    Args:
        config: Configuration to modify in place.
        server: Name of a registered server.
        model: Default model, ``None`` to fall back to the server's default.

    Raises:
        ServerNotFoundError: If the server is not registered.
    """
    get_server(config, server)
    config.defaults = Defaults(server=server, model=model)
