"""Config command group to demonstrate nested subcommands."""

from pydantic import BaseModel
from pydantic_settings import CliApp, CliSubCommand
from rich.console import Console
from rich.table import Table

from mads_genai.utils.config import get_settings

console = Console()


class ConfigShow(BaseModel):
    """Show the currently loaded settings."""

    def cli_cmd(self) -> None:
        """Print settings as a table."""
        table = Table(title="mads-genai settings")
        table.add_column("Key", style="cyan")
        table.add_column("Value")
        for key, value in get_settings().model_dump().items():
            table.add_row(key, str(value))
        console.print(table)


class Config(BaseModel):
    """Inspect the application configuration."""

    show: CliSubCommand[ConfigShow]

    def cli_cmd(self) -> None:
        """Dispatch to the selected config subcommand."""
        CliApp.run_subcommand(self)
