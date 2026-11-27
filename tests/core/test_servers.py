import pytest
from pydantic import ValidationError

from mads_genai.core.errors import (
    InvalidServerNameError,
    ServerExistsError,
    ServerNotFoundError,
)
from mads_genai.core.servers import (
    AppConfig,
    ServerConfig,
    add_server,
    get_server,
    load_config,
    remove_server,
    save_config,
    set_defaults,
    update_server,
)


@pytest.fixture
def lmstudio() -> ServerConfig:
    return ServerConfig(
        kind="lmstudio", url="http://localhost:1234/v1", default_model="qwen3-0.6b"
    )


@pytest.fixture
def config(lmstudio: ServerConfig) -> AppConfig:
    cfg = AppConfig()
    add_server(cfg, "lmstudio", lmstudio)
    return cfg


def test_load_missing_file_returns_empty_config(tmp_path):
    cfg = load_config(tmp_path / "config.toml")
    assert cfg == AppConfig()


def test_save_and_load_roundtrip(tmp_path, config):
    set_defaults(config, "lmstudio", "qwen3-0.6b")
    path = tmp_path / "sub" / "config.toml"

    save_config(config, path)

    assert load_config(path) == config
    assert not path.with_suffix(".toml.tmp").exists()


def test_saved_file_omits_none_values(tmp_path):
    cfg = AppConfig()
    add_server(cfg, "ollama", ServerConfig(kind="ollama", url="http://h:11434/v1"))
    path = tmp_path / "config.toml"

    save_config(cfg, path)

    assert "default_model" not in path.read_text()


def test_add_duplicate_raises(config, lmstudio):
    with pytest.raises(ServerExistsError):
        add_server(config, "lmstudio", lmstudio)


@pytest.mark.parametrize("name", ["", "LM", "lm studio", "-lm", "lm.local"])
def test_add_invalid_name_raises(name, lmstudio):
    with pytest.raises(InvalidServerNameError):
        add_server(AppConfig(), name, lmstudio)


def test_get_unknown_raises(config):
    with pytest.raises(ServerNotFoundError):
        get_server(config, "nope")


def test_invalid_url_rejected():
    with pytest.raises(ValidationError):
        ServerConfig(kind="lmstudio", url="kein-url")


def test_update_changes_fields(config):
    updated = update_server(config, "lmstudio", default_model="gemma3")

    assert updated.default_model == "gemma3"
    assert get_server(config, "lmstudio").default_model == "gemma3"
    assert str(updated.url) == "http://localhost:1234/v1"


def test_update_validates(config):
    with pytest.raises(ValidationError):
        update_server(config, "lmstudio", url="kein-url")
    assert str(get_server(config, "lmstudio").url) == "http://localhost:1234/v1"


def test_update_unknown_raises(config):
    with pytest.raises(ServerNotFoundError):
        update_server(config, "nope", default_model="x")


def test_remove_resets_defaults_pointing_to_server(config):
    set_defaults(config, "lmstudio", "qwen3-0.6b")

    remove_server(config, "lmstudio")

    assert "lmstudio" not in config.servers
    assert config.defaults.server is None
    assert config.defaults.model is None


def test_remove_keeps_other_defaults(config):
    add_server(config, "ollama", ServerConfig(kind="ollama", url="http://h:11434/v1"))
    set_defaults(config, "lmstudio")

    remove_server(config, "ollama")

    assert config.defaults.server == "lmstudio"


def test_remove_unknown_raises(config):
    with pytest.raises(ServerNotFoundError):
        remove_server(config, "nope")


def test_set_defaults_unknown_server_raises(config):
    with pytest.raises(ServerNotFoundError):
        set_defaults(config, "nope")
