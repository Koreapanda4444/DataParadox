import copy
import pytest
from dataparadox.engine import audit
from dataparadox.artifact import validate_artifact,ArtifactError
from dataparadox.contracts import ScanPolicy
from dataparadox.reproduction import reproduce
from test_contracts import metric,claim
from test_d01 import simpson


@pytest.mark.parametrize('kw,status',[({'allowed_split_columns':['missing']},'no_eligible_candidates'),({'allowed_transformations':[]},'empty_declared_space'),({'relation':'A_lt_B'},'not_started')])
def test_all_nonsearch_states_validate_independently(simpson,kw,status):
    d,_=simpson;r=audit(d,metric(),claim(**kw));validate_artifact(r)
    assert r['manifest']['claim_flip_search_status']==status


def test_partial_enumeration_and_schema_errors_block_replay(simpson):
    d,_=simpson;r=audit(d,metric(),claim(),ScanPolicy(max_candidates_generated=0))
    validate_artifact(r)
    assert r['manifest']['universe_size'] is None and not r['manifest']['enumeration_complete']
    del r['candidates']
    assert reproduce(r,d.source_path)['reproduction_status']=='blocked'


def test_extra_filter_or_multiple_exclusion_parameters_are_rejected(simpson):
    d,_=simpson;r=audit(d,metric(),claim(allowed_transformations=['exclude_whole_stratum']))
    r['candidates'][0]['transform_parameters']['additional_filter']={'s':['easy','hard']}
    with pytest.raises(ArtifactError):validate_artifact(r)


def test_exact_candidate_identity_and_costs_are_rechecked(simpson):
    d,_=simpson;r=audit(d,metric(),claim(allowed_transformations=['exclude_whole_stratum']))
    r['witnesses'][0]['witness_cost']['value_exact']={'numerator':1,'denominator':100}
    with pytest.raises(ArtifactError):validate_artifact(r)


def test_float_claim_threshold_uncertainty_never_becomes_a_witness(tmp_path):
    p=tmp_path/'means.csv'
    p.write_text('group,s,total,count\nA,e,45,50\nA,h,12,30\nB,e,19.00000000000001,20\nB,h,45,100\n')
    m=metric(kind='arithmetic_mean',value_sum='total',observation_count='count')
    r=audit(p,m,claim(minimum_effect='.05'))
    assert not r['witnesses'] and r['manifest']['claim_flip_search_status']=='indeterminate'
    assert r['findings'] and 'numerically_indeterminate_claim_contrast' in r['candidates'][0]['reason_codes']
    validate_artifact(r)


def test_known_and_unknown_excluded_support_are_distinguished(tmp_path):
    from dataparadox.data import load_dataset
    from dataparadox.population import baseline_frame
    from dataparadox.aggregate import metric_population
    p=tmp_path/'missing.csv';p.write_text('group,x,n\nA,,10\nA,1,\nB,1,2\n')
    d=load_dataset(p);_,accounting=metric_population(d,baseline_frame(d,[]),metric())
    assert accounting['excluded_known_support_by_group_exact']['A']=={'numerator':10,'denominator':1}
    assert accounting['excluded_unknown_support_row_count_by_group']['A']==1


def test_safe_baseline_remains_visible_when_subgroup_tables_are_suppressed(simpson):
    from dataparadox.report import render_html
    d,_=simpson;r=audit(d,metric(),claim());html=render_html(r)
    assert str(r['baseline_metrics']['effect_delta']) in html
    assert 'easy' not in html and 'hard' not in html


def test_arithmetic_corruption_and_legacy_schema_are_blocked(simpson):
    d,_=simpson;r=audit(d,metric(),claim())
    r['candidates'][0]['result']['subgroup_effects'][0]['A']['numerator_exact']['numerator']+=1
    with pytest.raises(ArtifactError):validate_artifact(r)
    old=audit(d,metric(),claim());old['artifact_schema_version']='1.5'
    assert reproduce(old,d.source_path)['reproduction_status']=='blocked'
