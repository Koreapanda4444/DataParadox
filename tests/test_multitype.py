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
