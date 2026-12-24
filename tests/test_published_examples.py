import json
from pathlib import Path
from dataparadox.artifact import validate_artifact


def test_published_runtime_examples_are_valid_and_separate_from_design_goldens():
    root=Path(__file__).parents[1]/'examples/results'
    for name in ('audit.json','audit_m010.json'):
        artifact=json.loads((root/name).read_text())
        validate_artifact(artifact)
        assert artifact['run']['engine_version']=='0.1.0'
        assert artifact['run'].get('fixture_status')!='design_example_not_runtime_output'
    assert json.loads((root/'audit.json').read_text())['manifest']['witness_item_count']==4
    assert json.loads((root/'audit_m010.json').read_text())['manifest']['witness_item_count']==0
    assert all(r['reproduction_status']=='matched' for r in json.loads((root/'replay_verification.json').read_text()).values())
