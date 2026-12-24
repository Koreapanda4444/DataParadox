from datetime import date,timedelta
import math
import pytest
from dataparadox.diagnostics import TrendSpec,trend_correlation
from dataparadox.api import reproduce_profile


def test_d09_declared_detrending_reduces_synthetic_cotrend(tmp_path):
    p=tmp_path/'trend.csv'
    p.write_text('time,x,y\n'+''.join(f'{date(2026,1,1)+timedelta(days=i)},{i+math.sin(i*.8)},{i+math.cos(i*1.3)}\n' for i in range(40)))
    spec=TrendSpec(time_column='time',x_column='x',y_column='y',input_timezone='UTC')
    r=trend_correlation(p,spec)
    assert r['raw_correlation']>.98 and r['sensitivity_observed']
    assert r['validation_status']=='blocked_missing_design' and r['causal_status']=='not_established'
    assert reproduce_profile(r,p)['reproduction_status']=='matched'


def test_d09_refuses_duplicate_times(tmp_path):
    p=tmp_path/'bad.csv';p.write_text('time,x,y\n'+''.join(f'2026-01-01,{i},{i*2}\n' for i in range(8)))
    with pytest.raises(ValueError):trend_correlation(p,TrendSpec(time_column='time',x_column='x',y_column='y',input_timezone='UTC'))


def test_d10_complete_case_changes_population_and_never_reconstructs_missing_samples(tmp_path):
    from dataparadox.diagnostics import missingness_sensitivity
    from test_contracts import metric
    p=tmp_path/'missing.csv';p.write_text('group,s,x,n\nA,e,1,10\nB,e,2,10\nA,h,1,10\nB,h,2,10\nA,,90,90\nB,,0,90\n')
    r=missingness_sensitivity(p,metric(),{'scenarios':[{'scenario_id':'complete_s','complete_case_columns':['s']}]})
    scenario=r['scenarios'][0]
    assert r['baseline_effect']>0 and scenario['effect_delta']<0 and scenario['population_changed']
    assert scenario['excluded_row_count']==2 and scenario['claim_witness_status'].startswith('not_applicable')
    assert r['missingness_mechanism']=='unknown'
    assert reproduce_profile(r,p)['reproduction_status']=='matched'


def test_d11_small_cells_warn_and_intervals_require_independence(tmp_path):
    from dataparadox.diagnostics import small_sample_diagnostics
    from test_contracts import metric
    p=tmp_path/'small.csv';p.write_text('group,s,x,n\nA,e,1,1\nB,e,0,2\nA,h,60,100\nB,h,50,100\n')
    r=small_sample_diagnostics(p,metric(),'s')
    assert sum(c['support_warning'] for c in r['cells'])==2
    assert all(c['wilson_interval'] is None for c in r['cells'])
    inferred=small_sample_diagnostics(p,metric(independence_confirmed=True),'s')
    assert all(c['wilson_interval'] is not None for c in inferred['cells'])


def test_d12_base_rates_have_distinct_denominators(tmp_path):
    from dataparadox.diagnostics import conditional_probabilities
    p=tmp_path/'joint.csv';p.write_text('disease,test,n\n1,1,90\n1,0,10\n0,1,90\n0,0,810\n')
    spec={'event_a_column':'disease','event_b_column':'test','event_a_positive_label':'1','event_a_negative_label':'0',
          'event_b_positive_label':'1','event_b_negative_label':'0','event_a_definition':'disease present','event_b_definition':'positive test',
          'observation_unit':'person','count_column':'n','semantics_confirmed':True}
    r=conditional_probabilities(p,spec)
    assert r['probabilities']['P_A_given_B']['value']==.5
    assert r['probabilities']['P_B_given_A']['value']==.9
    assert r['probabilities']['P_A']['value']==.1
    assert reproduce_profile(r,p)['reproduction_status']=='matched'
    with pytest.raises(ValueError):conditional_probabilities(p,spec|{'semantics_confirmed':False})


def test_d13_d14_are_warnings_and_all_ids_have_honest_roles():
    from dataparadox.interpretation import interpretation_risks,detector_capabilities
    from test_contracts import metric
    risks=interpretation_risks(metric())
    assert risks[0]['status']=='not_confirmable_without_external_population'
    assert risks[1]['reason_code']=='aggregate_to_individual_inference_risk'
    capabilities=detector_capabilities()
    assert [c['detector_id'] for c in capabilities]==[f'D{i:02}' for i in range(1,15)]
    assert capabilities[7]['role']=='common_layer' and capabilities[12]['role']=='interpretation_warning'
