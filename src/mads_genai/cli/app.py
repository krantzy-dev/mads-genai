"""Root CLI command and entry point."""

from typing import Annotated

import typer
from rich.console import Console
from rich.markup import escape

from mads_genai.cli.llm_server import server_app
from mads_genai.core import get_settings, setup_logging
from mads_genai.core.errors import MadsGenAIError

err_console = Console(stderr=True)

app = typer.Typer(
    name="mads-genai",
    help="GenAI-Werkzeuge für den Kurs Generative AI.",
    no_args_is_help=True,
    # locals in tracebacks could contain API tokens
    pretty_exceptions_show_locals=False,
)
app.add_typer(server_app, name="server")


@app.callback()
def callback(
    verbose: Annotated[
        bool, typer.Option("--verbose", "-v", help="Debug-Logging aktivieren.")
    ] = False,
) -> None:
    """Configure logging before any subcommand runs."""
    settings = get_settings()
    if verbose:
        settings = settings.model_copy(update={"log_level": "DEBUG"})
    setup_logging(settings)


def main() -> None:
    """Run the CLI and turn expected errors into a short message."""
    try:
        app()
    except MadsGenAIError as e:
        err_console.print(f"[red]Fehler:[/red] {escape(str(e))}")
        raise SystemExit(1) from None
