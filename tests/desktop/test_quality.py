from pathlib import Path
import pytest
from dataparadox.configuration import load_config
from dataparadox.desktop.inputs import inspect_input
from dataparadox.desktop.quality import diagnose
from dataparadox.desktop.preparation import PreparationError


def payload(path,**kwargs):
    metadata=inspect_input(path)
    return {'source':{k:metadata[k] for k in ('source_path','input_fingerprint','parse_options')},**kwargs}


def test_quality_scope_duplicates_whitespace_constants_and_mixed_types(tmp_path):
    path=tmp_path/'quality.csv';path.write_text('name,value,fixed\na,0,x\na,0,x\n b ,-1,x\n,word,x\n')
    result=diagnose(payload(path));columns={c['column']:c for c in result['columns']}
    assert result['scope']=='full' and result['checked_rows']==4
    assert result['duplicate_group_count']==1 and result['duplicate_row_count']==2 and result['duplicate_excess_rows']==1
    assert columns['name']['outer_whitespace']==1 and columns['name']['missing']==1
    assert columns['value']['mixed_numeric_text'] and columns['value']['negative_numeric']==1
    assert columns['fixed']['constant'] and not result['automatic_changes']
    sample=diagnose(payload(path,sample_limit=2));assert sample['scope']=='first_rows_sample' and sample['checked_rows']==2


def test_metric_quality_reuses_engine_validity_and_keeps_zero_zero_distinct(tmp_path):
    root=Path(__file__).parents[2];metric=load_config(root/'examples/metric.yaml')
    path=tmp_path/'metric.csv';path.write_text('method,admitted_count,applicants_count,difficulty\nA,2,1,easy\nA,0,0,easy\nB,1,-1,hard\nB,1,2,hard\n')
    result=diagnose(payload(path,metric=metric))['metric']
    assert result['invalid_rows_by_reason']=={'invalid_binomial_counts':2}
    assert result['excluded_rows_by_reason']=={'zero_zero_uninformative_row':1}
    assert result['calculation_status']=='blocked' and result['valid_rows_by_group']=={'B':1}
    assert result['small_group_warning'] and result['imbalanced_group_warning']


def test_quality_cancellation_and_source_change(tmp_path):
    path=tmp_path/'x.csv';path.write_text('x\n1\n');request=payload(path)
    with pytest.raises(PreparationError,match='cancelled'):diagnose(request,cancelled=lambda:True)
    path.write_text('x\n2\n')
    with pytest.raises(PreparationError,match='lineage'):diagnose(request)


def test_native_quality_worker_is_connected(qtbot,tmp_path):
    from PySide6.QtCore import QSettings
    from dataparadox.desktop.app import MainWindow
    from dataparadox.desktop.i18n import Preferences
    path=tmp_path/'x.csv';path.write_text('x\n1\n1\n')
    w=MainWindow(Preferences(QSettings(str(tmp_path/'prefs.ini'),QSettings.Format.IniFormat)));qtbot.addWidget(w);w.show();w.create_project(tmp_path/'x.dpx','Quality')
    w.request_import(path);qtbot.waitUntil(lambda:not w.jobs.busy,timeout=20000)
    panel=w.pages['data'].qualityPanel;panel.request(True);qtbot.waitUntil(lambda:not w.jobs.busy,timeout=20000)
    assert panel.result['duplicate_group_count']==1 and panel.model.rowCount()==1
    w.prefs.update(language='en');assert 'Full data' in panel.summary.text()
    w.create_project(tmp_path/'empty.dpx','Empty');assert panel.result is None and panel.model.rowCount()==0
