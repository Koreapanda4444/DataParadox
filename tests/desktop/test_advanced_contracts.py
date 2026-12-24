from pathlib import Path
from PySide6.QtCore import QSettings
from dataparadox.desktop.app import MainWindow
from dataparadox.desktop.i18n import Preferences
from dataparadox.desktop.inputs import inspect_input
from dataparadox.desktop.preview import query_page
from dataparadox.contracts import ScanPolicy


def test_advanced_policy_temporal_filters_and_claim_protocol_roundtrip(qtbot,tmp_path):
    w=MainWindow(Preferences(QSettings(str(tmp_path/'advanced.ini'),QSettings.Format.IniFormat)));qtbot.addWidget(w)
    w.request_import=lambda path,options=None,**kw:w.accept_input(inspect_input(path,options))
    w.request_preview=lambda p:w.pages['data'].apply_page(query_page(p))
    w.load_sample_project(tmp_path/'sample.dpx');run=w.pages['run'];setup=w.pages['setup']
    policy=ScanPolicy(max_candidates_executed=None,time_budget_seconds=None,max_candidates_generated=7,min_denominator_for_computation=12,subgroup_warning_denominator_below=40,top_k_per_family=5,random_seed=42,cache_max_bytes=8192,standardization_reference_weights={'easy':'0.4','hard':'0.6'},memory_budget_bytes=64*1024*1024)
    run.load_policy(policy.model_dump());assert run.policy()==policy
    fractional=policy.model_copy(update={'time_budget_seconds':0.125});run.load_policy(fractional.model_dump());assert run.policy()==fractional
    config={'time_column':'time','input_timezone':'Asia/Seoul','baseline_start':'2026-01-01','baseline_end_exclusive':'2027-01-01','minimum_window_days':1.,'minimum_support':'1','missing_time_policy':'defer','windows':[],
            'baseline_population_filters':[{'op':'eq','column':'method','value':'A'}]}
    # Layout metadata includes the time column; the engine still validates the real dataset at execution.
    metadata=w.dataset|{'columns':w.dataset['columns']+['time']};setup.advancedEditor.set_dataset(metadata)
    setup.advancedEditor.load_definition('time_windows',config)
    actual=setup.advancedEditor.configuration('time_windows')
    assert actual['baseline_population_filters'][0]['value']=='A'
    setup.advancedEditor.load_definition('aggregation',{'temporal_spec':config,'frequencies':['day','month']})
    assert setup.advancedEditor.configuration('aggregation')['temporal_spec']['baseline_population_filters']==actual['baseline_population_filters']
    setup.metricEditor.confirm.setChecked(True);claim=setup.claimEditor.claim_spec().model_dump();claim['holdout_validation']='registered_holdout'
    setup.claimEditor.load_definition(claim);assert setup.claimEditor.claim_spec().holdout_validation=='registered_holdout'
