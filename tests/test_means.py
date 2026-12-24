from fractions import Fraction
from dataparadox.aggregate import aggregate,comparison,metric_population
from dataparadox.data import load_dataset
from dataparadox.engine import audit
from dataparadox.influence import influence_diagnostic
from dataparadox.population import baseline_frame
from test_contracts import metric,claim


def test_d04_outlier_influence_preserves_original(tmp_path):
    path=tmp_path/'values.csv';raw='group,s,v,entity\nA,e,1,a\nA,h,1,b\nA,h,100,c\nB,e,5,d\nB,h,5,e\nB,h,5,f\n'
    path.write_text(raw)
    m=metric(kind='arithmetic_mean',grain='individual',value_column='v',entity_id='entity')
    r=audit(path,m,claim())
    e=next(e for e in r['evidence'] if e['detector_id']=='D04')
    assert e['diagnostic']['median_effect']==-4
    assert e['diagnostic']['leave_one_unit_out']['flipped_count']>=1
    assert path.read_text()==raw


def test_aggregated_mean_needs_sum_and_count_not_mean_of_means(tmp_path):
    p=tmp_path/'means.csv';p.write_text('group,s,total,count\nA,e,100,10\nA,h,2,2\nB,e,20,10\nB,h,12,2\n')
    d=load_dataset(p);m=metric(kind='arithmetic_mean',value_sum='total',observation_count='count')
    f,_=metric_population(d,baseline_frame(d,[]),m)
    a,b,delta=comparison(aggregate(f.frame,m),m.comparison_levels)
    assert a.value==Fraction(102,12)
    assert influence_diagnostic(f.frame,m)['median_status']=='not_computable_from_aggregate'


def test_float_near_boundary_is_not_forced_to_supported(tmp_path):
    p=tmp_path/'tiny.csv';p.write_text('group,s,v\nA,e,1.00000000000001\nA,h,1\nB,e,1\nB,h,1\n')
    m=metric(kind='arithmetic_mean',grain='individual',value_column='v')
    r=audit(p,m,claim())
    assert r['claim_status']=='numerically_indeterminate_at_baseline' and not r['witnesses']
