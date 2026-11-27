import pytest

from mads_genai.core import resolve
from mads_genai.core.credentials import TokenStore
from mads_genai.core.errors import SelectionError, ServerNotFoundError
from mads_genai.core.resolve import resolve_target
from mads_genai.core.servers import (
    AppConfig,
    ServerConfig,
    add_server,
    set_defaults,
)
from mads_genai.core.settings import Settings


@pytest.fixture
def settings(tmp_path, monkeypatch) -> Settings:
    # ignore real env vars and the real .env so local overrides don't leak in
    monkeypatch.delenv("MADS_SERVER", raising=False)
    monkeypatch.delenv("MADS_MODEL", raising=False)
    return Settings(_env_file=None, config_dir=tmp_path)


@pytest.fixture
def store(tmp_path) -> TokenStore:
    return TokenStore(tmp_path / "credentials.toml", use_keyring=False)


@pytest.fixture
def config() -> AppConfig:
    cfg = AppConfig()
    add_server(
        cfg,
        "lmstudio",
        ServerConfig(kind="lmstudio", url="http://lm:1234/v1", default_model="lm-def"),
    )
    add_server(cfg, "ollama", ServerConfig(kind="ollama", url="http://ol:11434/v1"))
    return cfg


@pytest.fixture
def fake_models(monkeypatch):
    calls = []

    def fake(server, token):
        calls.append((str(server.url), token))
        return ["m-a", "m-b"]

    monkeypatch.setattr(resolve, "list_models", fake)
    return calls


def run(config, store, settings, server=None, model=None, choose=None):
    return resolve_target(
        server, model, config=config, store=store, settings=settings, choose=choose
    )


# --- server ---------------------------------------------------------------


def test_argument_wins(config, store, settings):
    settings.server = "ollama"
    set_defaults(config, "ollama")

    target = run(config, store, settings, server="lmstudio")

    assert target.name == "lmstudio"


def test_env_beats_saved_default(config, store, settings):
    settings.server = "lmstudio"
    set_defaults(config, "ollama", "x")

    assert run(config, store, settings).name == "lmstudio"


def test_saved_default_used(config, store, settings):
    set_defaults(config, "lmstudio")

    assert run(config, store, settings).name == "lmstudio"


def test_single_server_picked_automatically(store, settings):
    cfg = AppConfig()
    only = ServerConfig(kind="vllm", url="http://v/v1", default_model="m")
    add_server(cfg, "only", only)

    assert run(cfg, store, settings).name == "only"


def test_no_servers_raises(store, settings):
    with pytest.raises(SelectionError, match="server add"):
        run(AppConfig(), store, settings)


def test_several_servers_without_chooser_raise(config, store, settings):
    with pytest.raises(SelectionError, match="--server"):
        run(config, store, settings)


def test_chooser_gets_sorted_server_names(config, store, settings):
    asked = []

    def choose(question, options):
        asked.append(options)
        return "lmstudio"

    assert run(config, store, settings, choose=choose).name == "lmstudio"
    assert asked == [["lmstudio", "ollama"]]


def test_chooser_abort_raises(config, store, settings):
    with pytest.raises(SelectionError):
        run(config, store, settings, choose=lambda q, o: None)


def test_unknown_server_raises(config, store, settings):
    with pytest.raises(ServerNotFoundError):
        run(config, store, settings, server="nope")


# --- model ----------------------------------------------------------------


def test_model_argument_wins(config, store, settings):
    settings.model = "env-model"
    set_defaults(config, "lmstudio", "saved")

    assert run(config, store, settings, model="arg").model == "arg"


def test_model_env_beats_saved(config, store, settings):
    settings.model = "env-model"
    set_defaults(config, "lmstudio", "saved")

    assert run(config, store, settings).model == "env-model"


def test_saved_model_used_for_its_server(config, store, settings):
    set_defaults(config, "lmstudio", "saved")

    assert run(config, store, settings).model == "saved"


def test_saved_model_ignored_for_other_server(config, store, settings, fake_models):
    set_defaults(config, "ollama", "ollama-model")

    target = run(config, store, settings, server="lmstudio")

    assert target.model == "lm-def"
    assert fake_models == []


def test_server_default_model_used(config, store, settings):
    assert run(config, store, settings, server="lmstudio").model == "lm-def"


def test_model_chooser_gets_live_list(config, store, settings, fake_models):
    store.set("ollama", "tok")
    asked = []

    def choose(question, options):
        asked.append(options)
        return options[1]

    target = run(config, store, settings, server="ollama", choose=choose)

    assert target.model == "m-b"
    assert asked == [["m-a", "m-b"]]
    assert fake_models == [("http://ol:11434/v1", "tok")]


def test_missing_model_without_chooser_raises(config, store, settings, fake_models):
    with pytest.raises(SelectionError, match="--model"):
        run(config, store, settings, server="ollama")
    assert fake_models == []


# --- target ---------------------------------------------------------------


def test_target_carries_token_and_builds_client(config, store, settings):
    store.set("lmstudio", "secret")

    target = run(config, store, settings, server="lmstudio")
    client = target.client()

    assert target.token == "secret"
    assert client.api_key == "secret"
    assert str(client.base_url) == "http://lm:1234/v1/"
