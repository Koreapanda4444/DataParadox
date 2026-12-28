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
    page.family.setCurrentIndex(0);w.display_artifact(boundary);page.sensitivity_confirmed=True;page.sensitive.setChecked(True)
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


def test_sensitive_chart_ticks_and_project_input_state_are_cleared(qtbot,tmp_path):
    from PySide6.QtCore import QSettings
    from dataparadox.desktop.app import MainWindow
    from dataparadox.desktop.i18n import Preferences
    from dataparadox.desktop.inputs import inspect_input
    from dataparadox.desktop.preview import query_page
    w=MainWindow(Preferences(QSettings(str(tmp_path/'privacy.ini'),QSettings.Format.IniFormat)));qtbot.addWidget(w)
    w.request_import=lambda path,options=None,**kw:w.accept_input(inspect_input(path,options))
    w.request_preview=lambda p:w.pages['data'].apply_page(query_page(p))
    w.load_sample_project(tmp_path/'old.dpx')
    result=audit(ROOT/'examples/simpson.csv',load_config(ROOT/'examples/metric.yaml'),load_config(ROOT/'examples/claim_m010.yaml'))
    w.display_artifact(result);page=w.pages['evidence'];page.sensitivity_confirmed=True;page.sensitive.setChecked(True)
    assert page.chart_rows and page.rateChart.getAxis('bottom')._tickLevels
    page.sensitive.setChecked(False)
    assert not page.chart_rows and page.rateChart.getAxis('bottom')._tickLevels==[]
    w.settings.set_budget({'max_candidates_executed':17,'time_budget_seconds':2.5})
    assert w.create_project(tmp_path/'new.dpx','New')
    assert w.pages['run'].policy().max_candidates_executed==17 and w.pages['run'].policy().time_budget_seconds==2.5
    assert not w.pages['data'].profileText.toPlainText() and w.pages['data'].profileView.metadata is None
    assert w.pages['data'].sourceLabel.text()=='—' and not w.pages['setup'].metricEditor.confirm.isChecked()
    assert w.pages['setup'].claimEditor.filters.filters()==[] and w.pages['evidence'].rateChart.getAxis('bottom')._tickLevels==[]

    for i in range(4):
        assert w.create_project(tmp_path/f'isolated-{i}.dpx',f'Isolated {i}')
        qtbot.wait(1)
        assert w.pages['setup'].metricEditor.definition()['positive_label'] is None
        assert w.pages['data'].profileView.model.rowCount()==0


def test_evidence_links_open_the_selected_core_record_and_coverage_contract(qtbot,tmp_path):
    from PySide6.QtCore import QSettings
    from dataparadox.desktop.app import MainWindow
    from dataparadox.desktop.i18n import Preferences
    result=audit(ROOT/'examples/simpson.csv',load_config(ROOT/'examples/metric.yaml'),load_config(ROOT/'examples/claim_m010.yaml'))
    w=MainWindow(Preferences(QSettings(str(tmp_path/'links.ini'),QSettings.Format.IniFormat)));qtbot.addWidget(w);w.display_artifact(result)
    page=w.pages['evidence'];page.sensitivity_confirmed=True;page.sensitive.setChecked(True)
    item=page.linkTree.topLevelItem(0).child(0);page.linkTree.setCurrentItem(item)
    assert page.selected_evidence_id==item.text(0)
    assert page.detailTree.topLevelItem(0).text(0)=='evidence'
    selected=next(e for e in result['evidence'] if e['evidence_id']==item.text(0))
    assert page.current_candidate['candidate_id']==selected['candidate_id']
    page.sensitive.setChecked(False)
    assert page.detailTree.topLevelItem(0).text(0)==w.prefs.text('show_sensitive')
    coverage=w.pages['coverage'].trees['coverage'];keys=[coverage.topLevelItem(i).text(0) for i in range(coverage.topLevelItemCount())]
    assert 'declared_space_definition' in keys


def test_subgroup_selection_survives_numeric_sort_and_links_to_chart(qtbot, tmp_path):
    from PySide6.QtCore import QSettings, Qt
    from dataparadox.desktop.app import MainWindow
    from dataparadox.desktop.i18n import Preferences
    result = audit(ROOT/'examples/simpson.csv', load_config(ROOT/'examples/metric.yaml'), load_config(ROOT/'examples/claim_m010.yaml'))
    w = MainWindow(Preferences(QSettings(str(tmp_path/'sort.ini'),QSettings.Format.IniFormat))); qtbot.addWidget(w)
    w.display_artifact(result); page = w.pages['evidence']
    page.sensitivity_confirmed = True; page.sensitive.setChecked(True)
    model = page.models['subgroups']; model.sort(0, Qt.SortOrder.DescendingOrder)
    page.tables['subgroups'].selectRow(0)
    assert page.selected_group_id[1] == 'hard'
    assert 'hard' in page.rateChart.toolTip()
    assert page.rateChart.getAxis('left').labelText == '%'
    page.chartMode.setCurrentIndex(1)
    assert page.rateChart.getAxis('left').labelText == '%p'


def test_empty_witness_view_explains_threshold_and_offers_repair(qtbot, tmp_path):
    from PySide6.QtCore import QSettings, Qt
    from dataparadox.desktop.app import MainWindow
    from dataparadox.desktop.i18n import Preferences
    result = audit(ROOT/'examples/simpson.csv',load_config(ROOT/'examples/metric.yaml'),load_config(ROOT/'examples/claim_m010.yaml'))
    w = MainWindow(Preferences(QSettings(str(tmp_path/'empty.ini'),QSettings.Format.IniFormat))); qtbot.addWidget(w)
    w.display_artifact(result); page=w.pages['alternatives']
    assert '0건' in page.emptyNotice.text() and not page.revise.isHidden()
    page.sensitivity_confirmed=True;page.sensitive.setChecked(True);page.tabs.setCurrentIndex(1)
    assert '거리 0' in page.emptyNotice.text()
    assert page.models['near_miss'].data(page.models['near_miss'].index(0,3))=='5.00 %p'
    assert page.tables['near_miss'].isColumnHidden(1)


def test_coverage_accounting_is_readable_and_does_not_replace_unknown_with_zero(qtbot, tmp_path):
    from PySide6.QtCore import QSettings
    from dataparadox.desktop.app import MainWindow
    from dataparadox.desktop.i18n import Preferences
    result = audit(ROOT/'examples/simpson.csv',load_config(ROOT/'examples/metric.yaml'),load_config(ROOT/'examples/claim_m010.yaml'))
    w=MainWindow(Preferences(QSettings(str(tmp_path/'account.ini'),QSettings.Format.IniFormat)));qtbot.addWidget(w);w.display_artifact(result)
    page=w.pages['coverage'];rows=page.accountModel.rows
    assert len(rows)==11 and rows[0][1]==1
    assert all('_count' not in str(row[0]) for row in rows)
    assert page.trees['coverage'].isHidden()
    assert '공간 밖' in page.primary['coverage'].text()


def test_run_switch_resets_consent_axes_tooltips_accessibility_and_copy(qtbot,tmp_path,qapp):
    from PySide6.QtCore import QSettings
    from dataparadox.desktop.app import MainWindow
    from dataparadox.desktop.i18n import Preferences
    metric=load_config(ROOT/'examples/metric.yaml');claim=load_config(ROOT/'examples/claim_m010.yaml')
    w=MainWindow(Preferences(QSettings(str(tmp_path/'run-privacy.ini'),QSettings.Format.IniFormat)));qtbot.addWidget(w)
    w.display_artifact(audit(ROOT/'examples/simpson.csv',metric,claim))
    page=w.pages['evidence'];page.sensitivity_confirmed=True;page.sensitive.setChecked(True)
    page.tables['subgroups'].selectRow(0)
    assert page.rateChart.toolTip()
    w.display_artifact(audit(ROOT/'examples/simpson.csv',metric,claim|{'minimum_effect':'0.05'}))
    assert not page.sensitive.isChecked() and not page.sensitivity_confirmed
    assert 'easy' not in page.rateChart.toolTip()+page.rateChart.accessibleDescription()
    ticks=str(page.rateChart.getAxis('bottom')._tickLevels)
    assert 'easy' not in ticks and 'hard' not in ticks
    page.tables['subgroups'].copy_selection()
    assert 'easy' not in qapp.clipboard().text()


def test_result_sort_selection_and_tab_survive_live_language_change(qtbot,tmp_path):
    from PySide6.QtCore import QSettings,Qt
    from dataparadox.desktop.app import MainWindow
    from dataparadox.desktop.i18n import Preferences
    w=MainWindow(Preferences(QSettings(str(tmp_path/'live-result.ini'),QSettings.Format.IniFormat)));qtbot.addWidget(w)
    w.display_artifact(audit(ROOT/'examples/simpson.csv',load_config(ROOT/'examples/metric.yaml'),load_config(ROOT/'examples/claim_m010.yaml')))
    page=w.pages['evidence'];page.sensitivity_confirmed=True;page.sensitive.setChecked(True)
    page.tables['subgroups'].sortByColumn(0,Qt.SortOrder.DescendingOrder);page.tables['subgroups'].selectRow(0)
    identifier=page.selected_group_id;page.tabs.setCurrentIndex(1)
    w.prefs.update(language='en',theme='dark')
    assert page.selected_group_id==identifier and page.tabs.currentIndex()==1
    assert page.models['subgroups'].rows[0][0]=='hard'


def test_project_switch_clears_new_hero_decomposition_and_accounting_widgets(qtbot,tmp_path):
    from PySide6.QtCore import QSettings
    from dataparadox.desktop.app import MainWindow
    from dataparadox.desktop.i18n import Preferences
    w=MainWindow(Preferences(QSettings(str(tmp_path/'derived-clear.ini'),QSettings.Format.IniFormat)));qtbot.addWidget(w)
    assert w.create_project(tmp_path/'first.dpx','First')
    w.display_artifact(audit(ROOT/'examples/simpson.csv',load_config(ROOT/'examples/metric.yaml'),load_config(ROOT/'examples/claim_m010.yaml')))
    evidence=w.pages['evidence'];evidence.sensitivity_confirmed=True;evidence.sensitive.setChecked(True)
    assert w.pages['overview'].effect.text() and evidence.compositionSummary.text()
    assert w.create_project(tmp_path/'second.dpx','Second')
    assert w.presenter is None and w.artifact is None
    assert not w.pages['overview'].effect.text() and not w.pages['overview'].effect.toolTip()
    assert not w.pages['overview'].explanation.text() and not evidence.compositionSummary.text()
    assert evidence.visible_groups==[] and evidence.selected_group_id is None
    assert w.pages['coverage'].accountModel.rowCount()==0
    assert not any(label.text() for label in w.pages['coverage'].primary.values())
