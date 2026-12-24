import pytest
from typer.testing import CliRunner
from dataparadox.cli import app
from dataparadox.configuration import ConfigError, load_config, save_config
from dataparadox.data import load_dataset
from dataparadox.setup import confirm_metric, propose_metrics
from test_contracts import metric


def test_proposals_require_confirmation_and_roundtrip(tmp_path):
    path = tmp_path / "data.csv"
    path.write_text("group,x,n\nA,1,2\nB,0,3\n")
    data = load_dataset(path)
    proposal = propose_metrics(data)
    assert all(p["required_confirmation"] for p in proposal["proposals"])
    definition = metric().model_dump()
    assert confirm_metric(data, definition)["status"] == "needs_confirmation"
    confirmed = confirm_metric(data, definition, confirmed=True)
    out = tmp_path / "metric.yaml"
    save_config(out, confirmed)
    assert metric(**load_config(out)) == confirmed
    with pytest.raises(ConfigError): save_config(out, confirmed)


def test_noninteractive_cli_does_not_confirm(tmp_path):
    path = tmp_path / "data.csv"
    path.write_text("group,x,n\nA,1,2\nB,0,3\n")
    out = tmp_path / "proposal.json"
    result = CliRunner().invoke(app,["setup",str(path),"--out",str(out)])
    assert result.exit_code == 0, result.output
    assert load_config(out)["status"] == "needs_confirmation"


@pytest.mark.parametrize("text", ["x: 1\nx: 2\n", "!!python/object/apply:os.system ['true']", "- one\n- two"])
def test_unsafe_or_ambiguous_configuration(tmp_path, text):
    path = tmp_path / "bad.yaml"
    path.write_text(text)
    with pytest.raises(ConfigError): load_config(path)
