from dataparadox.engine import audit
from dataparadox.artifact import validate_artifact
from test_contracts import metric,claim


def test_d02_independent_heterogeneity_shares_anchor_with_partial(tmp_path):
    p=tmp_path/'partial.csv'
    p.write_text('group,s,x,n\nA,e,4,10\nB,e,5,10\nA,h,9,10\nB,h,1,10\n')
    r=audit(p,metric(),claim())
    validate_artifact(r)
    assert len(r['findings'])==1 and r['manifest']['finding_count']==1
    assert {e['detector_id'] for e in r['evidence']}=={'D01','D02'}
    assert len({e['phenomenon_id'] for e in r['evidence']})==1
    assert next(e for e in r['evidence'] if e['detector_id']=='D02')['subtype']=='directional_heterogeneity'


def test_d02_effect_variation_without_simpson(tmp_path):
    p=tmp_path/'heterogeneous.csv'
    p.write_text('group,s,x,n\nA,e,8,10\nB,e,1,10\nA,h,7,10\nB,h,6,10\n')
    r=audit(p,metric(),claim())
    assert r['candidates'][0]['math_reversal_status']=='no_reversal'
    assert len(r['findings'])==1 and r['findings'][0]['finding_class']=='heterogeneity'
    assert r['evidence'][0]['detector_id']=='D02' and not r['witnesses']


def test_d03_pooled_vs_uniform_and_declared_standardization(tmp_path):
    from test_d01 import simpson
    from dataparadox.contracts import ScanPolicy
    p=tmp_path/'rates.csv'
    p.write_text('group,s,x,n\nA,e,45,50\nA,h,12,30\nB,e,19,20\nB,h,45,100\n')
    r=audit(p,metric(),claim(),ScanPolicy(standardization_reference_weights={'e':'0.5','h':'0.5'}))
    e=next(e for e in r['evidence'] if e['detector_id']=='D03')
    assert e['estimand_comparison']['standardized']['effect_exact']=={'numerator':-1,'denominator':20}
    assert len(r['findings'])==1
    validate_artifact(r)


def test_count_rate_uses_exposure_and_can_exceed_one(tmp_path):
    p=tmp_path/'exposure.csv';p.write_text('group,s,x,n\nA,e,100,1.5\nA,h,20,1\nB,e,30,1\nB,h,10,2\n')
    m=metric(kind='count_rate',event_count='x',exposure_sum='n',exposure_unit='person-hour',observation_period='same_shift')
    r=audit(p,m,claim())
    assert r['baseline_metrics']['A']['value']==48
    assert r['candidates'][0]['math_reversal_status']=='not_applicable_metric_kind'
    assert all(e['detector_id']!='D01' for e in r['evidence'])


def test_fractional_exposure_has_no_implicit_integer_witness_cost(tmp_path):
    p=tmp_path/'exposure.csv';p.write_text('group,s,x,n\nA,e,45,50\nA,h,12,30\nB,e,19,20\nB,h,45,100\n')
    m=metric(kind='count_rate',event_count='x',exposure_sum='n',exposure_unit='person-hour',observation_period='same_shift')
    r=audit(p,m,claim())
    assert r['manifest']['claim_flip_search_status']=='indeterminate' and not r['witnesses']
    assert 'blocked_missing_exposure_witness_cost_contract' in r['candidates'][0]['reason_codes']


def test_d07_family_envelopes_and_d08_context(tmp_path):
    from dataparadox.robustness import ranking_stability
    p=tmp_path/'s.csv';p.write_text('group,s,x,n\nA,e,45,50\nA,h,12,30\nB,e,19,20\nB,h,45,100\n')
    r=audit(p,metric(),claim(allowed_transformations=['stratify','exclude_whole_stratum']))
    envelope=r['robustness_envelope']['families']
    assert envelope['stratify']['flipped']==2 and envelope['exclude_whole_stratum']['flipped']==2
    assert r['multiple_testing_context']['status']=='descriptive_no_pvalues'
    assert any(e['detector_id']=='D07' for e in r['evidence'])
    validate_artifact(r)
    ranks=ranking_stability({'A':3,'B':2},{'declared':{'A':1,'B':4},'different':{'A':2,'C':3}})
    assert not ranks['scenarios'][0]['retained'] and ranks['scenarios'][1]['status']=='not_comparable'
