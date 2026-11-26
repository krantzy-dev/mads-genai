"""Root CLI command and entry point."""

from pydantic import Field
from pydantic_settings import BaseSettings, CliApp, CliSubCommand, SettingsConfigDict

from mads_genai.cli.commands import Config
from mads_genai.utils import get_settings, setup_logging


class MadsGenAI(BaseSettings):
    """GenAI toolkit for the MADS Generative AI course."""

    model_config = SettingsConfigDict(
        cli_prog_name="mads-genai",
        cli_kebab_case=True,
        cli_implicit_flags=True,
        env_prefix="MADS_CLI_",
    )

    verbose: bool = Field(default=False, description="Enable debug logging.")

    config: CliSubCommand[Config]

    def cli_cmd(self) -> None:
        """Configure logging and dispatch to the selected subcommand."""
        settings = get_settings()
        if self.verbose:
            settings = settings.model_copy(update={"log_level": "DEBUG"})
        setup_logging(settings)
        CliApp.run_subcommand(self)


def main() -> None:
    """Run the mads-genai CLI."""
    CliApp.run(MadsGenAI)
