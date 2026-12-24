"""Independent static fixture checks; these do not call the analysis engine."""
import copy
import csv
import hashlib
import io
import json
import re
from fractions import Fraction
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator, ValidationError

FIXTURES=Path(__file__).parent/'fixtures'
SCHEMA=Path(__file__).parents[1]/'src/dataparadox/schemas/DataParadox_v1.7_RunArtifact.schema.json'


def static_check(g):
    Draft202012Validator(json.loads(SCHEMA.read_text())).validate(g)
    candidates={c['candidate_id']:c for c in g['candidates']}
    evidence={e['evidence_id']:e for e in g['evidence']}
    witnesses={w['witness_id']:w for w in g['witnesses']}
    assert len(candidates)==len(g['candidates'])==g['manifest']['candidate_count']==g['candidate_index']['count']
    assert len(witnesses)==g['manifest']['witness_item_count']==g['claim_flip_summary']['witness_item_count']
    assert g['manifest']['claim_flip_search_status']==g['claim_flip_summary']['claim_flip_search_status']
    m=g['manifest']
    assert m['candidate_count']==sum(m[k+'_count'] for k in ['ineligible','deferred','budget_not_evaluated','finding','no_finding','execution_error'])
    assert m['eligible_count']==sum(m[k+'_count'] for k in ['budget_not_evaluated','finding','no_finding','execution_error'])
    assert m['executed_count']==m['finding_count']+m['no_finding_count']
    assert m['execution_attempted_count']==m['executed_count']+m['execution_error_count']
    for c in candidates.values():
        assert bool(c['witness_ids'])==c['claim_flip_observed']
        for e in c['evidence_ids']: assert evidence[e]['candidate_id']==c['candidate_id']
        for w in c['witness_ids']: assert witnesses[w]['candidate_id']==c['candidate_id']
    for f in g['findings']:
        assert all(c in candidates for c in f['candidate_ids'])
        assert all(e in evidence for e in f['evidence_ids'])
        assert all(w in witnesses for w in f['witness_ids'])


@pytest.mark.parametrize('suffix,expected',[('m0',2),('m010',0)])
def test_static_golden_contracts(suffix,expected):
    g=json.loads((FIXTURES/f'DataParadox_v1.7_RunArtifact_Golden_{suffix}.json').read_text())
    static_check(g)
    assert len(g['witnesses'])==expected
    assert g['run']['engine_version']=='not_executed_design_fixture'
    assert g['reproduction']['reproduction_status']=='not_run'


def test_independent_csv_mathematics_and_document_schema():
    raw=(FIXTURES/'DataParadox_v1.7_Simpson_fixture.csv').read_bytes()
    g=json.loads((FIXTURES/'DataParadox_v1.7_RunArtifact_Golden_m0.json').read_text())
    assert g['run']['input_fingerprint']=='sha256:'+hashlib.sha256(raw).hexdigest()
    rows=list(csv.DictReader(io.StringIO(raw.decode())))
    rates={}
    for group in ['A','B']:
        selected=[r for r in rows if r['method']==group]
        rates[group]=Fraction(sum(int(r['admitted_count']) for r in selected),sum(int(r['applicants_count']) for r in selected))
    assert rates['A']-rates['B']==Fraction(43,240)
    for level in ['easy','hard']:
        a,b=[next(r for r in rows if r['method']==group and r['difficulty']==level) for group in ['A','B']]
        assert Fraction(int(a['admitted_count']),int(a['applicants_count']))-Fraction(int(b['admitted_count']),int(b['applicants_count']))==Fraction(-1,20)
    spec=(Path(__file__).parents[1]/'docs/SPECIFICATION_v1.8.md').read_text()
    section=spec.split('### 9.6.4 v1.7 기계 검증 스키마',1)[1]
    assert json.loads(SCHEMA.read_text())==json.loads(re.search(r'```json\n(.*?)```',section,re.S).group(1))


@pytest.mark.parametrize('field',['planned_frame_rules','math_reversal_status'])
def test_required_candidate_fields_cannot_disappear(field):
    g=json.loads((FIXTURES/'DataParadox_v1.7_RunArtifact_Golden_m0.json').read_text())
    del g['candidates'][0][field]
    with pytest.raises(ValidationError): static_check(g)
