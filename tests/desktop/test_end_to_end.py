from pathlib import Path
from PySide6.QtCore import QSettings,Qt
from dataparadox.desktop.app import MainWindow
from dataparadox.desktop.i18n import Preferences


def make_window(qtbot,tmp_path):
    w=MainWindow(Preferences(QSettings(str(tmp_path/'settings.ini'),QSettings.Format.IniFormat)));qtbot.addWidget(w);w.show()
    assert w.load_sample_project(tmp_path/'sample.dpx')
    qtbot.waitUntil(lambda:w.dataset is not None and not w.jobs.busy,timeout=45000)
    return w


def test_gui_only_sample_audit_thresholds_and_scan_use_actual_worker(qtbot,tmp_path):
    w=make_window(qtbot,tmp_path);setup=w.pages['setup'];setup.metricEditor.confirm.setChecked(True)
    w.navigate('run');qtbot.mouseClick(w.pages['run'].startButton,Qt.MouseButton.LeftButton)
    qtbot.waitUntil(lambda:w.artifact is not None and not w.jobs.busy,timeout=45000)
    assert w.artifact['manifest']['witness_item_count']==2
    assert w.project.history()[0]['status']=='completed' and w.project.history()[0]['artifact_path']
    setup.claimEditor.threshold.setText('0.10');old=w.artifact['run']['run_id'];w.start_analysis()
    qtbot.waitUntil(lambda:not w.jobs.busy and w.artifact['run']['run_id']!=old,timeout=45000)
    assert w.artifact['manifest']['witness_item_count']==0 and len(w.artifact['near_miss']['items'])==2
    w.pages['run'].mode.setCurrentIndex(w.pages['run'].mode.findData('scan'));w.artifact=None;w.start_analysis()
    qtbot.waitUntil(lambda:w.artifact is not None and not w.jobs.busy,timeout=45000)
    assert w.artifact['artifact_profile']=='scan' and w.artifact['claim_registration_status']=='not_registered_exploratory_scan'
