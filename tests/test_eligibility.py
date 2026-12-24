import pytest
from dataparadox.data import load_dataset
from dataparadox.eligibility import metric_gate, partition_diagnostics
from test_contracts import metric


@pytest.fixture
def data(tmp_path):
    p=tmp_path/'x.csv'
    p.write_text('group,s,x,n\nA,e,1,2\nB,e,1,2\nA,h,1,3\nB,h,2,3\n')
    return load_dataset(p)


def test_metric_semantics_and_inference(data):
    assert metric_gate(data,metric()).status == 'eligible'
    assert metric_gate(data,metric(semantics_status='proposed')).status == 'deferred'
    assert metric_gate(data,metric(denominator='absent')).status == 'ineligible'
    assert metric_gate(data,metric(cluster_id='s')).inference_support == 'blocked_missing_design'
    assert metric_gate(data,metric(sample_weight='n')).status == 'deferred'


def test_partition_overlap_and_outcome_gates(data):
    d=partition_diagnostics(data,data.frame,metric(),'s')
    assert d['status']=='eligible' and len(d['per_level_support'])==2
    assert partition_diagnostics(data,data.frame,metric(),'group')['status']=='ineligible'
    assert partition_diagnostics(data,data.frame,metric(),'unknown')['status']=='ineligible'
