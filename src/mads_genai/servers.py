"""Persistence of registered model servers."""

import tomllib
from pathlib import Path

import tomli_w


def load_servers(path: Path) -> list[str]:
    """Load registered server URLs.

    Args:
        path: Path to the servers TOML file.

    Returns:
        List of server URLs, empty if the file does not exist.
    """
    if not path.exists():
        return []
    with path.open("rb") as f:
        data = tomllib.load(f)
    return [server["url"] for server in data.get("servers", [])]


def register_server(url: str, path: Path) -> bool:
    """Add a server URL to the TOML file.

    Args:
        url: Server URL to register.
        path: Path to the servers TOML file.

    Returns:
        True if the server was added, False if it was already registered.
    """
    servers = load_servers(path)
    if url in servers:
        return False
    servers.append(url)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as f:
        tomli_w.dump({"servers": [{"url": u} for u in servers]}, f)
    return True
