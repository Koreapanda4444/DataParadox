from fractions import Fraction
import pytest
from dataparadox.contracts import ScanPolicy
from dataparadox.engine import audit
from test_contracts import metric,claim
from test_d01 import simpson
from test_golden import static_check


@pytest.mark.parametrize('threshold,count',[('0',2),('0.05',0),('0.1',0)])
def test_actual_engine_thresholds_are_independent_of_d01(simpson,threshold,count):
    d,f=simpson
    r=audit(d,metric(),claim(minimum_effect=threshold))
    static_check(r)
    assert r['manifest']['candidate_count']==1 and len(r['findings'])==1
    assert r['candidates'][0]['math_reversal_status']=='strict_simpson_reversal'
    assert len(r['witnesses'])==count
    assert r['manifest']['claim_flip_search_status']==('observed_with_full_coverage' if count else 'no_flip_within_declared_space')


def test_population_change_costs_and_separate_anchors(simpson):
    d,f=simpson
    r=audit(d,metric(),claim(allowed_transformations=['stratify','exclude_whole_stratum']))
    static_check(r)
    ws=[w for w in r['witnesses'] if w['flip_type']=='population_change_contrast']
    assert sorted(w['witness_cost']['value'] for w in ws)==[.35,.65]
    assert len({c['phenomenon_id'] for c in r['candidates']})==3
    assert all(w['support_A']>0 and w['support_B']>0 for w in ws)


def test_skipped_empty_budget_and_deterministic_ids(simpson):
    d,f=simpson
    skipped=audit(d,metric(),claim(relation='A_lt_B'))
    assert skipped['manifest']['claim_flip_search_status']=='not_started'
    empty=audit(d,metric(),claim(allowed_split_columns=[]))
    assert empty['manifest']['claim_flip_search_status']=='empty_declared_space'
    a=audit(d,metric(),claim(),ScanPolicy(max_candidates_executed=0))
    assert a['manifest']['budget_not_evaluated_count']==1 and a['candidates'][0]['resolved_analysis_fingerprint'] is None
    b=audit(d,metric(),claim())
    assert a['candidates'][0]['candidate_id']==b['candidates'][0]['candidate_id']
    assert a['run']['run_id']!=b['run']['run_id']


def test_changed_frame_even_same_direction_blocks_witness(tmp_path):
    p=tmp_path/'x.csv'
    p.write_text('group,s,x,n\nA,e,45,50\nA,h,12,30\nB,e,19,20\nB,h,45,100\nA,,10,10\nB,,1,10\n')
    r=audit(p,metric(),claim(missing_split_policy='complete_case_with_accounting'))
    assert r['candidates'][0]['math_reversal_status']=='strict_simpson_reversal'
    assert r['candidates'][0]['baseline_frame_comparability']=='changed'
    assert len(r['witnesses'])==0 and len(r['findings'])==1
    assert r['manifest']['claim_flip_search_status']=='indeterminate'
