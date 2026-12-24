from dataparadox.contracts import ScanPolicy
from dataparadox.planner import Planner
from test_contracts import claim,metric
from test_d01 import simpson


def test_authorized_finite_space_and_pre_execution_ids(simpson):
    d,f=simpson
    c=claim(allowed_transformations=['stratify','exclude_whole_stratum'])
    p=Planner(d,f,metric(),c,ScanPolicy())
    candidates=list(p.candidates())
    assert len(candidates)==3 and p.enumeration_complete
    assert len({r['candidate_id'] for r in candidates})==3
    assert all(r['resolution_status']=='not_resolved' and r['resolved_analysis_fingerprint'] is None for r in candidates)
    assert {r['transform_parameters'].get('excluded_stratum_key') for r in candidates}=={None,'easy','hard'}
    assert candidates==list(Planner(d,f,metric(),c,ScanPolicy()).candidates())


def test_duplicate_and_ineligible_candidates_keep_identity(simpson):
    d,f=simpson
    p=Planner(d,f,metric(),claim(allowed_split_columns=['s','s','absent']),ScanPolicy())
    candidates=list(p.candidates())
    assert len(candidates)==2 and p.duplicate_suppressed_count==1
    invalid=next(r for r in candidates if r['split_columns']==['absent'])
    assert invalid['terminal_status']=='ineligible' and invalid['candidate_id']


def test_lazy_partial_enumeration_does_not_claim_size(simpson):
    d,f=simpson
    p=Planner(d,f,metric(),claim(allowed_transformations=['stratify','exclude_whole_stratum']),ScanPolicy())
    next(p.candidates())
    assert not p.enumeration_complete and len(p.generated_ids)==1
