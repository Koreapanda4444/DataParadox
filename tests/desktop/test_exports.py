from pathlib import Path
import json
import pytest
from dataparadox.configuration import load_config
from dataparadox.engine import audit
from dataparadox.desktop.exports import export_result
from dataparadox.desktop.services import DesktopService
ROOT=Path(__file__).parents[2]


def test_exports_keep_canonical_facts_guard_disclosure_and_replay(tmp_path):
    result=audit(ROOT/'examples/simpson.csv',load_config(ROOT/'examples/metric.yaml'),load_config(ROOT/'examples/claim_m010.yaml'))
    for suffix in ('json','html','md','zip'):
        path=tmp_path/('private.'+suffix);assert export_result(result,path)['output_created'];assert path.is_file()
    assert json.loads((tmp_path/'private.json').read_text())==result
    assert 'no_flip_within_declared_space' in (tmp_path/'private.html').read_text()
    shared=tmp_path/'shared.json';blocked=export_result(result,shared,profile='share_redacted',share_policy={})
    assert not blocked['output_created'] and not shared.exists()
    approved={'explicit_export_request':True,'disclosure_context_confirmed':True,'data_classification':'synthetic','allow_derived_statuses':True,'minimum_group_support':2}
    assert export_result(result,shared,profile='share_redacted',share_policy=approved)['output_created']
    text=shared.read_text();assert result['run']['input_fingerprint'] not in text and 'difficulty' not in text
    with pytest.raises(ValueError):export_result(result,ROOT/'examples/simpson.csv')
    assert DesktopService().execute({'action':'bundle_reproduce','payload':{'bundle_path':str(tmp_path/'private.zip'),'data':str(ROOT/'examples/simpson.csv')}}).payload['reproduction_status']=='matched'
