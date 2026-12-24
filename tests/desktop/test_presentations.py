from pathlib import Path
from dataparadox.engine import audit
from dataparadox.configuration import load_config
from dataparadox.desktop.presentation import ResultPresenter
from dataparadox.desktop.overview import OverviewPage

ROOT=Path(__file__).parents[2]


def test_summary_does_not_equate_mathematical_reversal_to_claim_flip():
    result=audit(ROOT/'examples/simpson.csv',load_config(ROOT/'examples/metric.yaml'),load_config(ROOT/'examples/claim_m010.yaml'))
    summary=ResultPresenter(result).summary()
    assert summary['math_statuses']==['strict_simpson_reversal']
    assert summary['counters']['witness_item_count']==0 and summary['claim_flip_search_status']=='no_flip_within_declared_space'
    assert summary['validation_statuses']==['not_validated'] and summary['threshold']=='0.1'
    assert summary['baseline_effect_exact']=={'numerator':43,'denominator':240}


def test_evidence_charts_match_core_values_and_sensitive_details_are_opt_in(qtbot,tmp_path):
    from PySide6.QtCore import QSettings
    from dataparadox.desktop.app import MainWindow
    from dataparadox.desktop.i18n import Preferences
    result=audit(ROOT/'examples/simpson.csv',load_config(ROOT/'examples/metric.yaml'),load_config(ROOT/'examples/claim_m010.yaml'))
    w=MainWindow(Preferences(QSettings(str(tmp_path/'ui.ini'),QSettings.Format.IniFormat)));qtbot.addWidget(w)
    w.display_artifact(result);page=w.pages['evidence']
    assert not page.chart_rows
    page.sensitivity_confirmed=True;page.sensitive.setChecked(True)
    assert len(page.chart_rows)==2 and all(row[5]==-.05 for row in page.chart_rows)
    assert page.models['frames'].rowCount()==3
    assert page.linkTree.topLevelItemCount()==1 and page.linkTree.topLevelItem(0).childCount()>=1


def test_alternatives_separate_cost_families_and_preserve_strict_boundary(qtbot,tmp_path):
    from PySide6.QtCore import QSettings
    from dataparadox.desktop.app import MainWindow
    from dataparadox.desktop.i18n import Preferences
    metric=load_config(ROOT/'examples/metric.yaml');claim=load_config(ROOT/'examples/claim.yaml')
    result=audit(ROOT/'examples/simpson.csv',metric,claim)
    w=MainWindow(Preferences(QSettings(str(tmp_path/'ui.ini'),QSettings.Format.IniFormat)));qtbot.addWidget(w);w.display_artifact(result)
    page=w.pages['alternatives'];page.sensitivity_confirmed=True;page.sensitive.setChecked(True)
    assert page.models['witnesses'].rowCount()==4
    page.family.setCurrentIndex(page.family.findData('exclude_whole_stratum'))
    assert page.models['witnesses'].rowCount()==2
    assert sorted(row[5] for row in page.models['witnesses'].rows)==[.35,.65]
    boundary=audit(ROOT/'examples/simpson.csv',metric,load_config(ROOT/'examples/claim_m010.yaml')|{'minimum_effect':'0.05'})
    page.family.setCurrentIndex(0);w.display_artifact(boundary)
    assert page.models['near_miss'].rowCount()==2 and all(row[3]==0 for row in page.models['near_miss'].rows)
    assert all(row[5]==w.prefs.state('boundary_not_flipped') for row in page.models['near_miss'].rows)


def test_coverage_inspector_preserves_incomplete_accounting_and_no_inference_promotion(qtbot,tmp_path):
    from PySide6.QtCore import QSettings
    from dataparadox.desktop.app import MainWindow
    from dataparadox.desktop.i18n import Preferences
    metric=load_config(ROOT/'examples/metric.yaml');claim=load_config(ROOT/'examples/claim_m010.yaml')
    from dataparadox.contracts import ScanPolicy
    claim['allowed_transformations']=['stratify','exclude_whole_stratum']
    result=audit(ROOT/'examples/simpson.csv',metric,claim,ScanPolicy(max_candidates_executed=1))
    w=MainWindow(Preferences(QSettings(str(tmp_path/'ui.ini'),QSettings.Format.IniFormat)));qtbot.addWidget(w);w.display_artifact(result)
    page=w.pages['coverage'];tree=page.trees['coverage']
    values={tree.topLevelItem(i).text(0):tree.topLevelItem(i).text(1) for i in range(tree.topLevelItemCount())}
    assert values['exhaustive_within_declared_space']=='False'
    assert int(values['budget_not_evaluated_count'])>0
    assert values['claim_flip_search_status']=='no_flip_in_evaluated_candidates'
    assert page.holdoutStatus.text()==w.prefs.state('not_validated')
