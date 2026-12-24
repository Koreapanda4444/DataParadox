from fractions import Fraction
import pytest
from dataparadox.aggregate import metric_population
from dataparadox.data import load_dataset
from dataparadox.detectors import evaluate_d01, analysis_anchor
from dataparadox.population import baseline_frame, reference_frame
from test_contracts import metric


@pytest.fixture
def simpson(tmp_path):
    path=tmp_path/'simpson.csv'
    path.write_text('group,s,x,n\nA,easy,45,50\nA,hard,12,30\nB,easy,19,20\nB,hard,45,100\n')
    d=load_dataset(path)
    frame,_=metric_population(d,baseline_frame(d,[]),metric())
    return d,frame


def frac(d): return Fraction(d['numerator'],d['denominator'])


def test_exact_simpson_and_symmetric_decomposition(simpson):
    d,f=simpson
    r=evaluate_d01(f,metric(),'s')
    assert r['math_reversal_status']=='strict_simpson_reversal'
    assert frac(r['baseline_effect_exact'])==Fraction(43,240)
    assert all(frac(g['effect_exact'])==Fraction(-1,20) for g in r['subgroup_effects'])
    assert frac(r['contribution']['within_exact'])==Fraction(-1,20)
    assert frac(r['contribution']['composition_exact'])==Fraction(11,48)
    assert sum(frac(g['within_contribution_exact'])+frac(g['composition_contribution_exact']) for g in r['subgroup_effects'])==Fraction(43,240)


def test_missing_frame_counterexample_never_combines_populations(tmp_path):
    p=tmp_path/'x.csv'
    p.write_text('group,s,x,n\nA,e,1,10\nB,e,2,10\nA,h,1,10\nB,h,2,10\nA,,90,90\nB,,0,90\n')
    d=load_dataset(p);f,_=metric_population(d,baseline_frame(d,[]),metric())
    ref,_=reference_frame(d,f,'s','complete_case_with_accounting','group')
    r=evaluate_d01(ref,metric(),'s')
    assert r['math_reversal_status']=='no_reversal'
    assert analysis_anchor(d.input_fingerprint,metric(),f,ref,'s') != analysis_anchor(d.input_fingerprint,metric(),f,f,'s')


@pytest.mark.parametrize('rows,expected',[
    ('A,e,4,10\nB,e,5,10\nA,h,9,10\nB,h,1,10\n','partial_reversal'),
    ('A,e,5,10\nB,e,5,10\nA,h,5,10\nB,h,5,10\n','no_reversal'),
    ('A,e,9,10\nB,e,1,10\nA,h,8,10\nB,h,2,10\n','no_reversal')])
def test_partial_tie_and_no_reversal(tmp_path,rows,expected):
    p=tmp_path/'x.csv';p.write_text('group,s,x,n\n'+rows)
    d=load_dataset(p);f,_=metric_population(d,baseline_frame(d,[]),metric())
    assert evaluate_d01(f,metric(),'s')['math_reversal_status']==expected
