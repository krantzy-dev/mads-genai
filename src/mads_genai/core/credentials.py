"""Storage of API tokens, kept separate from the server registry.

Tokens are looked up in this order:

1. Environment variable ``MADS_TOKEN_<NAME>`` (override, never written)
2. The system keyring, if a usable backend is available
3. ``credentials.toml`` with file permissions ``0600``
"""

import logging
import os
import stat
import tomllib
from pathlib import Path
from typing import Literal

import keyring
import keyring.errors
import tomli_w

logger = logging.getLogger(__name__)

KEYRING_SERVICE = "mads-genai"

TokenSource = Literal["env", "keyring", "file"]


def env_var_name(name: str) -> str:
    """Return the environment variable that overrides a server's token.

    Args:
        name: Server name, e.g. ``uni-gpu``.

    Returns:
        The variable name, e.g. ``MADS_TOKEN_UNI_GPU``.
    """
    return "MADS_TOKEN_" + name.upper().replace("-", "_")


def keyring_available() -> bool:
    """Check whether a usable keyring backend is installed.

    The ``fail`` backend, used when nothing else is available, has priority 0.

    Returns:
        True if tokens can be stored in the keyring.
    """
    try:
        return keyring.get_keyring().priority > 0
    except Exception:  # backend detection itself may fail on exotic systems
        return False


class TokenStore:
    """Read, write and delete tokens per server name.

    Args:
        credentials_file: Path to the fallback ``credentials.toml``.
        use_keyring: Force keyring usage on or off. ``None`` detects it
            automatically via :func:`keyring_available`.
    """

    def __init__(self, credentials_file: Path, *, use_keyring: bool | None = None):
        """Initialize the store; see the class docstring for arguments."""
        self.credentials_file = credentials_file
        self.use_keyring = keyring_available() if use_keyring is None else use_keyring

    def get(self, name: str) -> str | None:
        """Return the token of a server.

        Args:
            name: Server name.

        Returns:
            The token, or ``None`` if none is stored.
        """
        return self._lookup(name)[1]

    def source(self, name: str) -> TokenSource | None:
        """Return where the token of a server would be read from.

        Args:
            name: Server name.

        Returns:
            ``"env"``, ``"keyring"``, ``"file"`` or ``None`` if no token exists.
        """
        return self._lookup(name)[0]

    def set(self, name: str, token: str) -> TokenSource:
        """Store a token in the keyring, or in the file if no keyring is usable.

        Args:
            name: Server name.
            token: Token to store.

        Returns:
            Where the token was stored.
        """
        if self.use_keyring:
            keyring.set_password(KEYRING_SERVICE, name, token)
            return "keyring"
        tokens = self._read_file()
        tokens[name] = token
        self._write_file(tokens)
        return "file"

    def delete(self, name: str) -> bool:
        """Delete a token from the keyring and from the file.

        Both locations are cleaned up so no stale token survives a backend
        change. Environment variables are not touched.

        Args:
            name: Server name.

        Returns:
            True if a token was removed from at least one location.
        """
        removed = False
        if self.use_keyring:
            try:
                keyring.delete_password(KEYRING_SERVICE, name)
                removed = True
            except keyring.errors.PasswordDeleteError:
                pass
        tokens = self._read_file()
        if tokens.pop(name, None) is not None:
            self._write_file(tokens)
            removed = True
        return removed

    def _lookup(self, name: str) -> tuple[TokenSource | None, str | None]:
        """Find a token following the documented lookup order."""
        if token := os.environ.get(env_var_name(name)):
            return "env", token
        if self.use_keyring and (token := keyring.get_password(KEYRING_SERVICE, name)):
            return "keyring", token
        if token := self._read_file().get(name):
            return "file", token
        return None, None

    def _read_file(self) -> dict[str, str]:
        """Read all tokens from the file, warning about loose permissions."""
        path = self.credentials_file
        if not path.exists():
            return {}
        mode = stat.S_IMODE(path.stat().st_mode)
        if mode & 0o077:
            logger.warning(
                "%s ist für andere lesbar (Rechte %o). Empfohlen: chmod 600 %s",
                path,
                mode,
                path,
            )
        with path.open("rb") as f:
            return dict(tomllib.load(f).get("tokens", {}))

    def _write_file(self, tokens: dict[str, str]) -> None:
        """Write all tokens atomically to a file with permissions 0600."""
        path = self.credentials_file
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(path.suffix + ".tmp")
        tmp.unlink(missing_ok=True)  # O_CREAT keeps the mode of existing files
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "wb") as f:
            tomli_w.dump({"tokens": tokens}, f)
        tmp.replace(path)
