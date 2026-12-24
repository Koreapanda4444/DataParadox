import pytest
from dataparadox.validation import wilson_interval,adjust_test_family,comparison_uncertainty
from dataparadox.engine import audit
from test_d01 import simpson
from test_contracts import metric,claim


def test_wilson_reference_and_newcombe_conditions(simpson):
    low,high=wilson_interval(5,10)
    assert low==pytest.approx(.23659309,abs=1e-7) and high==pytest.approx(.76340691,abs=1e-7)
    d,f=simpson
    assert comparison_uncertainty(f.frame,metric())['validation_status']=='not_validated'
    result=comparison_uncertainty(f.frame,metric(independence_confirmed=True))
    assert result['inference_scope']=='sampling_inference' and result['validation_status']!='confirmed_on_holdout'
    assert comparison_uncertainty(f.frame,metric(cluster_id='s',independence_confirmed=True))['validation_status']=='blocked_missing_design'


def test_holm_bh_family_and_invalid_selection():
    tests=[{'test_id':str(i),'pvalue':p} for i,p in enumerate([.01,.04,.03])]
    holm=adjust_test_family(tests,['0','1','2'],method='holm',predeclared=True)
    assert [t['adjusted_pvalue'] for t in holm['tests']]==pytest.approx([.03,.06,.06])
    bh=adjust_test_family(tests,['0','1','2'],method='bh',predeclared=True)
    assert [t['adjusted_pvalue'] for t in bh['tests']]==pytest.approx([.03,.04,.04])
    with pytest.raises(ValueError):adjust_test_family(tests,['0'],predeclared=True)
    with pytest.raises(ValueError):adjust_test_family(tests,['0','1','2'])
