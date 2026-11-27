import pytest
from typer.testing import CliRunner

from mads_genai.cli import app as app_module
from mads_genai.cli.app import app, main
from mads_genai.core.credentials import TokenStore, env_var_name
from mads_genai.core.errors import MadsGenAIError
from mads_genai.core.servers import (
    AppConfig,
    ServerConfig,
    add_server,
    save_config,
    set_defaults,
)
from mads_genai.core.settings import get_settings

runner = CliRunner()


@pytest.fixture(autouse=True)
def config_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("MADS_CONFIG_DIR", str(tmp_path))
    for name in ("lmstudio", "ollama"):
        monkeypatch.delenv(env_var_name(name), raising=False)
    get_settings.cache_clear()
    yield tmp_path
    get_settings.cache_clear()


def test_help_lists_server_group():
    result = runner.invoke(app, ["--help"])

    assert result.exit_code == 0
    assert "server" in result.output


def test_server_list_empty_hints_add():
    result = runner.invoke(app, ["server", "list"])

    assert result.exit_code == 0
    assert "server add" in result.output


def test_server_list_shows_table(config_dir):
    cfg = AppConfig()
    add_server(
        cfg,
        "lmstudio",
        ServerConfig(kind="lmstudio", url="http://lm:1234/v1", default_model="qwen"),
    )
    add_server(cfg, "ollama", ServerConfig(kind="ollama", url="http://ol:11434/v1"))
    set_defaults(cfg, "lmstudio")
    save_config(cfg, config_dir / "config.toml")
    TokenStore(config_dir / "credentials.toml", use_keyring=False).set(
        "lmstudio", "secret"
    )

    result = runner.invoke(app, ["server", "list"])

    assert result.exit_code == 0
    assert "* lmstudio" in result.output
    assert "ollama" in result.output
    assert "http://lm:1234/v1" in result.output
    assert "✓ (file)" in result.output
    assert "✗" in result.output
    assert "secret" not in result.output


def test_main_turns_known_errors_into_exit_code_1(monkeypatch, capsys):
    def boom():
        raise MadsGenAIError("kaputt [x]")

    monkeypatch.setattr(app_module, "app", boom)

    with pytest.raises(SystemExit) as exc:
        main()

    assert exc.value.code == 1
    assert "Fehler: kaputt [x]" in capsys.readouterr().err
