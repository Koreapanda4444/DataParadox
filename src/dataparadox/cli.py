"""Command line display and configuration entry point."""

import typer
from . import __version__

app = typer.Typer(no_args_is_help=True, help="Local statistical conclusion audit.")


@app.command()
def version():
    """Show the engine version."""
    typer.echo(__version__)


if __name__ == "__main__":
    app()
