import polars as pl
import pytest
from dataparadox.desktop.inputs import inspect_input,verify_reference,InputError


def test_import_csv_parquet_copy_and_changed_reference(tmp_path):
    p=tmp_path/'개인 데이터.csv';raw=b'g,x,n\nA,1,2\nB,0,3\n';p.write_bytes(raw)
    metadata=inspect_input(p);assert metadata['profile']['row_count']==2 and p.read_bytes()==raw
    copied=inspect_input(p,copy_directory=tmp_path/'copies');assert copied['copied'] and copied['source_path']!=str(p)
    parquet=tmp_path/'data.parquet';pl.DataFrame({'g':['A','B'],'x':[1,0],'n':[2,3]}).write_parquet(parquet)
    assert inspect_input(parquet)['source_format']=='parquet'
    p.write_bytes(raw+b'A,0,1\n')
    assert verify_reference(p,metadata['input_fingerprint'])['status']=='stale'
    with pytest.raises(InputError):inspect_input(p,expected_fingerprint=metadata['input_fingerprint'])


def test_profile_and_distribution_are_structural_and_bounded(tmp_path):
    p=tmp_path/'input.csv';p.write_text('g,x,n\n'+''.join(f'A,{i%2},1\n' for i in range(1200)))
    m=inspect_input(p)
    assert m['distributions']['x']['sampled'] and m['distributions']['x']['sample_size']==1000
    assert sum(r['count'] for r in m['distributions']['x']['items'])==1000
    assert all(c['semantics_status']=='structural' for c in m['profile']['columns'])
    assert all(c['inference_support']!='confirmed_on_holdout' for c in m['metric_capabilities'])


def test_profile_count_column_does_not_collide_with_polars_count_alias(tmp_path):
    p=tmp_path/'count.csv';p.write_text('count,preview_count,preview_value\n1,2,3\n2,3,4\n')
    result=inspect_input(p)
    assert set(result['distributions'])=={'count','preview_count','preview_value'}
    assert sum(item['count'] for item in result['distributions']['count']['items'])==2
