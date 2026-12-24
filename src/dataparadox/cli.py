"""Command line display and configuration entry point."""

import typer
from . import __version__

app = typer.Typer(no_args_is_help=True, help="Local statistical conclusion audit.")


@app.command()
def version():
    """Show the engine version."""
    typer.echo(__version__)



@app.command()
def profile(data: str):
    """Describe structural types, missingness and quality without guessing semantics."""
    import json
    from .data import load_dataset, profile_dataset
    typer.echo(json.dumps(profile_dataset(load_dataset(data)), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    app()
