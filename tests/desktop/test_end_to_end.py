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
    w.pages['run'].mode.setCurrentIndex(w.pages['run'].mode.findData('scan'));w.pages['run'].limit.setValue(0);w.artifact=None;w.start_analysis()
    qtbot.waitUntil(lambda:w.artifact is not None and not w.jobs.busy,timeout=45000)
    assert w.artifact['artifact_profile']=='scan' and w.artifact['claim_registration_status']=='not_registered_exploratory_scan'
    assert w.project.run(w.displayed_run_id)['status']=='partial'
    assert w.artifact['analyses'][0]['manifest']['budget_not_evaluated_count']>0


def test_history_reopens_and_recalculates_without_changing_canonical_result(qtbot,tmp_path,monkeypatch):
    w=make_window(qtbot,tmp_path);w.pages['setup'].metricEditor.confirm.setChecked(True);w.start_analysis()
    qtbot.waitUntil(lambda:w.artifact is not None and not w.jobs.busy,timeout=45000)
    identifier=w.displayed_run_id;fingerprint=w.project.run(identifier)['artifact_fingerprint'];w.close()
    reopened=MainWindow(Preferences(QSettings(str(tmp_path/'reopen.ini'),QSettings.Format.IniFormat)));qtbot.addWidget(reopened);reopened.show()
    assert reopened.open_project(tmp_path/'sample.dpx')
    qtbot.waitUntil(lambda:reopened.dataset is not None and not reopened.jobs.busy,timeout=45000)
    history=reopened.pages['history'];history.open_selected()
    qtbot.waitUntil(lambda:reopened.artifact is not None and not reopened.jobs.busy,timeout=45000)
    assert reopened.displayed_run_id==identifier and reopened.artifact['manifest']['witness_item_count']==2
    history.reproduce_selected()
    qtbot.waitUntil(lambda:not reopened.jobs.busy,timeout=45000)
    assert reopened.project.run(identifier)['reproduction_status']=='matched'
    assert reopened.project.run(identifier)['artifact_fingerprint']==fingerprint
    assert reopened.pages['setup'].metricEditor.confirm.isChecked()

    from PySide6.QtWidgets import QFileDialog,QMessageBox
    monkeypatch.setattr(QMessageBox,'warning',lambda *a,**kw:QMessageBox.StandardButton.Yes)
    for suffix in ('html','json','md','zip'):
        target=tmp_path/('한글 report.'+suffix)
        monkeypatch.setattr(QFileDialog,'getSaveFileName',lambda *a,_path=target,**kw:(str(_path),''))
        qtbot.mouseClick(history.exportButton,Qt.MouseButton.LeftButton)
        qtbot.waitUntil(lambda:not reopened.jobs.busy,timeout=45000)
        assert target.is_file()
    assert len(reopened.project.exports(identifier))==4
