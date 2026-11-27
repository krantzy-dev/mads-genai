"""CLI commands to manage LLM servers."""

import typer
from rich.console import Console
from rich.markup import escape
from rich.table import Table

from mads_genai.cli.context import load_context

server_app = typer.Typer(help="LLM-Server verwalten.", no_args_is_help=True)
console = Console()


@server_app.command("list")
def list_servers() -> None:
    """Registrierte Server anzeigen."""
    ctx = load_context()
    if not ctx.config.servers:
        console.print(
            "Noch keine Server registriert. "
            "Lege einen an mit [bold]mads-genai server add[/bold]."
        )
        return

    default = ctx.config.defaults.server
    table = Table(title="LLM-Server")
    table.add_column("Name", style="cyan")
    table.add_column("Typ")
    table.add_column("URL")
    table.add_column("Default-Modell")
    table.add_column("Token")

    for name, server in sorted(ctx.config.servers.items()):
        source = ctx.store.source(name)
        token = f"[green]✓[/green] ({source})" if source else "[red]✗[/red]"
        marker = "* " if name == default else ""
        table.add_row(
            marker + name,
            server.kind,
            escape(str(server.url)),
            escape(server.default_model or "-"),
            token,
        )

    console.print(table)
    if default:
        console.print("* = Default-Server")
