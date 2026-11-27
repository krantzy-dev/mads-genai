import logging
import stat

import keyring
import keyring.errors
import pytest
from keyring.backend import KeyringBackend

from mads_genai.core.credentials import KEYRING_SERVICE, TokenStore, env_var_name


class MemoryKeyring(KeyringBackend):
    """In-memory keyring so tests never touch the real system keyring."""

    priority = 1

    def __init__(self):
        super().__init__()
        self.store: dict[tuple[str, str], str] = {}

    def get_password(self, service, username):
        return self.store.get((service, username))

    def set_password(self, service, username, password):
        self.store[(service, username)] = password

    def delete_password(self, service, username):
        try:
            del self.store[(service, username)]
        except KeyError:
            raise keyring.errors.PasswordDeleteError(username) from None


@pytest.fixture(autouse=True)
def _no_token_env(monkeypatch):
    for name in ("lmstudio", "uni-gpu"):
        monkeypatch.delenv(env_var_name(name), raising=False)


@pytest.fixture
def memory_keyring():
    original = keyring.get_keyring()
    backend = MemoryKeyring()
    keyring.set_keyring(backend)
    yield backend
    keyring.set_keyring(original)


@pytest.fixture
def file_store(tmp_path) -> TokenStore:
    return TokenStore(tmp_path / "credentials.toml", use_keyring=False)


@pytest.fixture
def keyring_store(tmp_path, memory_keyring) -> TokenStore:
    return TokenStore(tmp_path / "credentials.toml", use_keyring=True)


def test_env_var_name():
    assert env_var_name("uni-gpu") == "MADS_TOKEN_UNI_GPU"
    assert env_var_name("lmstudio") == "MADS_TOKEN_LMSTUDIO"


def test_missing_token_returns_none(file_store):
    assert file_store.get("lmstudio") is None
    assert file_store.source("lmstudio") is None


def test_file_roundtrip(file_store):
    assert file_store.set("lmstudio", "secret") == "file"

    assert file_store.get("lmstudio") == "secret"
    assert file_store.source("lmstudio") == "file"


def test_file_has_mode_600(file_store):
    file_store.set("lmstudio", "secret")

    mode = stat.S_IMODE(file_store.credentials_file.stat().st_mode)
    assert mode == 0o600


def test_file_keeps_other_tokens(file_store):
    file_store.set("lmstudio", "a")
    file_store.set("uni-gpu", "b")

    assert file_store.get("lmstudio") == "a"
    assert file_store.get("uni-gpu") == "b"


def test_loose_permissions_warn(file_store, caplog):
    file_store.set("lmstudio", "secret")
    file_store.credentials_file.chmod(0o644)

    with caplog.at_level(logging.WARNING):
        file_store.get("lmstudio")

    assert "chmod 600" in caplog.text


def test_env_overrides_file(file_store, monkeypatch):
    file_store.set("uni-gpu", "from-file")
    monkeypatch.setenv("MADS_TOKEN_UNI_GPU", "from-env")

    assert file_store.get("uni-gpu") == "from-env"
    assert file_store.source("uni-gpu") == "env"


def test_delete_from_file(file_store):
    file_store.set("lmstudio", "secret")

    assert file_store.delete("lmstudio") is True
    assert file_store.get("lmstudio") is None
    assert file_store.delete("lmstudio") is False


def test_keyring_roundtrip(keyring_store, memory_keyring):
    assert keyring_store.set("lmstudio", "secret") == "keyring"

    assert memory_keyring.store[(KEYRING_SERVICE, "lmstudio")] == "secret"
    assert not keyring_store.credentials_file.exists()
    assert keyring_store.get("lmstudio") == "secret"
    assert keyring_store.source("lmstudio") == "keyring"


def test_keyring_falls_back_to_file(tmp_path, memory_keyring):
    TokenStore(tmp_path / "credentials.toml", use_keyring=False).set("lmstudio", "f")
    store = TokenStore(tmp_path / "credentials.toml", use_keyring=True)

    assert store.get("lmstudio") == "f"
    assert store.source("lmstudio") == "file"


def test_delete_cleans_keyring_and_file(tmp_path, memory_keyring):
    path = tmp_path / "credentials.toml"
    TokenStore(path, use_keyring=False).set("lmstudio", "old")
    store = TokenStore(path, use_keyring=True)
    store.set("lmstudio", "new")

    assert store.delete("lmstudio") is True
    assert memory_keyring.store == {}
    assert store.get("lmstudio") is None
