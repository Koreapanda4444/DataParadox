import copy,json
import pytest
from jsonschema import ValidationError
from dataparadox.artifact import validate_artifact,ArtifactError
from dataparadox.engine import audit
from test_contracts import metric,claim
from test_d01 import simpson
from test_golden import FIXTURES


def test_production_and_design_artifacts_validate(simpson):
    d,_=simpson
    assert validate_artifact(audit(d,metric(),claim()))['reference_status']=='valid'
    for suffix in ['m0','m010']:
        assert validate_artifact(json.loads((FIXTURES/f'DataParadox_v1.7_RunArtifact_Golden_{suffix}.json').read_text()))['schema_status']=='valid'


@pytest.mark.parametrize('change',[
    lambda r:r['candidates'].append(copy.deepcopy(r['candidates'][0])),
    lambda r:r['witnesses'][0].update(candidate_id='missing'),
    lambda r:r['witnesses'][0].update(contrasted_effect_exact={'numerator':0,'denominator':1}),
    lambda r:r['candidates'][0].update(baseline_frame_comparability='changed'),
    lambda r:r['manifest'].update(witness_item_count=0),
    lambda r:r['candidate_index'].update(uri='indexes/x.jsonl'),
    lambda r:r['candidates'][0].update(math_reversal_status='no_reversal'),
    lambda r:r['run'].update(config_fingerprint='fake')])
def test_mutations_are_rejected(simpson,change):
    d,_=simpson;r=audit(d,metric(),claim());change(r)
    with pytest.raises((ArtifactError,ValidationError,ValueError)):validate_artifact(r)
