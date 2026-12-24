import json,zipfile
import pytest
from dataparadox.bundle import export_bundle,inspect_bundle,reproduce_bundle
from dataparadox.engine import audit
from test_contracts import metric,claim
from test_d01 import simpson


@pytest.mark.parametrize('external',[False,True])
def test_bundle_storage_xor_and_actual_replay(simpson,tmp_path,external):
    d,_=simpson;r=audit(d,metric(),claim());out=tmp_path/'replay.zip'
    export_bundle(r,out,external_index=external)
    with zipfile.ZipFile(out) as archive:
        canonical=json.loads(archive.read('run_artifact.json'))
        assert ('candidates' in canonical)==(not external)
        assert ('indexes/candidates.jsonl' in archive.namelist())==external
        assert all(not name.endswith('.csv') for name in archive.namelist())
    assert inspect_bundle(out)['bundle_integrity_status']=='valid'
    assert reproduce_bundle(out,d.source_path)['reproduction_status']=='matched'
    assert reproduce_bundle(out)['reproduction_status']=='blocked'


def test_checksum_and_unsafe_path_are_blocked(simpson,tmp_path):
    d,_=simpson;out=tmp_path/'replay.zip';export_bundle(audit(d,metric(),claim()),out)
    bad=tmp_path/'bad.zip'
    with zipfile.ZipFile(out) as source,zipfile.ZipFile(bad,'w') as dest:
        for name in source.namelist():dest.writestr(name,b'corrupt' if name=='metric_spec.json' else source.read(name))
    assert inspect_bundle(bad)['bundle_integrity_status']=='invalid'
    unsafe=tmp_path/'unsafe.zip'
    with zipfile.ZipFile(unsafe,'w') as archive:archive.writestr('../outside.json','{}')
    assert inspect_bundle(unsafe)['reproduction_status']=='blocked'
