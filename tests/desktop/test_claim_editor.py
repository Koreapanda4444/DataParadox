from PySide6.QtCore import QSettings
from dataparadox.desktop.app import MainWindow
from dataparadox.desktop.i18n import Preferences
from dataparadox.desktop.filters import FilterEditor


def test_claim_editor_preserves_decimal_direction_transformation_and_ast(qtbot,tmp_path):
    prefs=Preferences(QSettings(str(tmp_path/'ui.ini'),QSettings.Format.IniFormat));w=MainWindow(prefs);qtbot.addWidget(w)
    from dataparadox.desktop.inputs import inspect_input
    from dataparadox.desktop.preview import query_page
    w.request_import=lambda path,options=None,**kw:w.accept_input(inspect_input(path,options))
    w.request_preview=lambda request:w.pages['data'].apply_page(query_page(request))
    w.load_sample_project(tmp_path/'sample.dpx');setup=w.pages['setup'];setup.metricEditor.confirm.setChecked(True)
    setup.claimEditor.threshold.setText('0.1000');setup.claimEditor.exclude.setChecked(True)
    claim=setup.claimEditor.claim_spec();assert claim.minimum_effect=='0.1' and claim.allowed_split_columns==['difficulty']
    assert claim.allowed_transformations==['stratify','exclude_whole_stratum']
    filters=[{'op':'or','children':[{'op':'eq','column':'method','value':'A'},{'op':'gt','column':'applicants_count','value':20}]}]
    setup.claimEditor.filters.load_filters(filters);parsed=setup.claimEditor.filters.filters()
    assert parsed[0]['op']=='or' and parsed[0]['children'][1]['value']==20
    assert '__import__' not in str(parsed)
