import json
from dataparadox import audit,scan,ScanConfig
from dataparadox.api import validate_scan_artifact,reproduce_profile
from test_contracts import metric,claim
from test_d01 import simpson


def test_python_audit_and_scan_export_same_engine(simpson,tmp_path):
    d,_=simpson
    r=audit(d,metric(),claim());path=tmp_path/'audit.json';r.export_json(path)
    assert json.loads(path.read_text())['manifest']['witness_item_count']==2
    result=scan(d.source_path,ScanConfig(metrics=[metric()],split_columns=['s']))
    validate_scan_artifact(result.artifact)
    assert len(result['analyses'][0]['findings'])==1
    assert 'claim_spec' not in result.artifact and result['validation_status']=='not_validated'
    assert reproduce_profile(result.artifact,d.source_path)['reproduction_status']=='matched'


def test_automatic_scan_neutral_binary_and_tied_baseline_heterogeneity(tmp_path):
    p=tmp_path/'raw.csv';p.write_text('group,s,y\nA,e,1\nA,h,0\nB,e,0\nB,h,1\n')
    m=metric(kind='binomial_rate',grain='individual',target='y',positive_label='1',negative_label='0',numerator=None,denominator=None)
    result=scan(p,ScanConfig(metrics=[m],split_columns=['s']))
    assert any(e['detector_id']=='D02' for e in result['analyses'][0]['evidence'])
    auto=scan(p)
    assert auto['claim_registration_status']=='not_registered_exploratory_scan'
    assert all(a['metric_spec']['unit']=='proportion' for a in auto['analyses'])
