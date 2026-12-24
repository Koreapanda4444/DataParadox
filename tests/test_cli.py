from typer.testing import CliRunner
from dataparadox.cli import app


def test_cli_help():
    assert CliRunner().invoke(app, ["--help"]).exit_code == 0
