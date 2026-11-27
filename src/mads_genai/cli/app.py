from pydantic import BaseModel, Field, HttpUrl
from pydantic_settings import BaseSettings, CliApp, CliPositionalArg, CliSubCommand

from mads_genai.core.settings import get_settings
from mads_genai.servers import register_server


class Hello(BaseModel):
    """Sagt Hallo."""

    name: str = "World"

    def cli_cmd(self) -> None:
        """Gibt die Begrüßung aus."""
        print(f"Hello, {self.name}!")


class ServerRegister(BaseModel):
    """Registriert einen Server."""

    url: CliPositionalArg[HttpUrl]

    def cli_cmd(self) -> None:
        """Speichert die URL in der Server-Datei."""
        path = get_settings().config_dir / "servers.toml"
        if register_server(str(self.url), path):
            print(f"Registriert: {self.url} -> {path}")
        else:
            print(f"Bereits registriert: {self.url}")


class Server(BaseModel):
    """Server verwalten."""

    register_: CliSubCommand[ServerRegister] = Field(alias="register")

    def cli_cmd(self) -> None:
        """Führt den gewählten Server-Subcommand aus."""
        CliApp.run_subcommand(self)


class MadsGenAI(BaseSettings, cli_prog_name="mads-genai"):
    """mads-genai CLI."""

    hello: CliSubCommand[Hello]
    server: CliSubCommand[Server]

    def cli_cmd(self) -> None:
        """Führt den gewählten Subcommand aus."""
        CliApp.run_subcommand(self)


def main() -> None:
    """Einstiegspunkt der CLI."""
    CliApp.run(MadsGenAI)
