import copy,json,zipfile
import pytest
from dataparadox.engine import audit
from dataparadox.sharing import redact_for_sharing,export_shared,SharePolicy
from test_contracts import metric,claim
from test_d01 import simpson


def test_sparse_and_unknown_context_block_before_file_creation(simpson,tmp_path):
    d,_=simpson;r=audit(d,metric(),claim());p=tmp_path/'public.json'
    result=export_shared(r,p,SharePolicy(explicit_export_request=True,disclosure_context_confirmed=True,data_classification='synthetic',allow_derived_statuses=True))
    assert result['share_status']=='blocked_policy' and not p.exists()
    assert redact_for_sharing(r,SharePolicy())['share_status']=='blocked_policy'


@pytest.mark.parametrize('suffix',['.json','.html','.md','.zip'])
def test_all_shared_formats_omit_sensitive_metadata_and_preserve_source(tmp_path,suffix):
    p=tmp_path/'private-patient-name.csv';p.write_text('group,s,x,n\nA,SECRET_LABEL,450,500\nA,SECRET_TWO,120,300\nB,SECRET_LABEL,190,200\nB,SECRET_TWO,450,1000\n')
    r=audit(p,metric(),claim(claim_id='SECRET_CLAIM'));original=copy.deepcopy(r)
    policy=SharePolicy(explicit_export_request=True,disclosure_context_confirmed=True,data_classification='synthetic',allow_derived_statuses=True)
    target=tmp_path/('shared'+suffix)
    assert export_shared(r,target,policy)['output_created']
    if suffix=='.zip':
        with zipfile.ZipFile(target) as archive:content=b''.join(archive.read(n) for n in archive.namelist()).decode()
    else:content=target.read_text()
    assert all(secret not in content for secret in ['SECRET_LABEL','SECRET_TWO','SECRET_CLAIM',r['run']['input_fingerprint'],r['candidates'][0]['candidate_id']])
    assert 'redacted_nonreplayable' in content and r==original
