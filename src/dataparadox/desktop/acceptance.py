"""Unattended native GUI acceptance using only synthetic fixtures and GUI actions."""

import json
from pathlib import Path
import platform
import sys
import time
import traceback
from PySide6.QtCore import Qt,QSettings
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QFileDialog,QMessageBox,QApplication,QScrollArea,QInputDialog
from . import DESKTOP_VERSION
from .app import MainWindow
from .i18n import Preferences


def run_acceptance(output,*,resume=False):
    output=Path(output).absolute();output.mkdir(parents=True,exist_ok=True)
    evidence={'desktop_version':DESKTOP_VERSION,'platform':platform.platform(),'python':sys.version,'frozen':bool(getattr(sys,'frozen',False)),
              'executable':sys.executable,'qt_platform':QApplication.platformName(),'steps':[]}
    window=None;original_save=QFileDialog.getSaveFileName;original_warning=QMessageBox.warning;original_open=QFileDialog.getOpenFileName;original_name=QInputDialog.getText
    def wait_for(predicate,seconds=90):
        end=time.monotonic()+seconds
        while not predicate():
            if time.monotonic()>end:raise TimeoutError('acceptance_step_timeout')
            QTest.qWait(30)
    def idle():wait_for(lambda:not window.jobs.busy)
    def click(button):
        parent=button.parentWidget()
        while parent:
            if isinstance(parent,QScrollArea):parent.ensureWidgetVisible(button)
            parent=parent.parentWidget()
        QTest.qWait(20);QTest.mouseClick(button,Qt.MouseButton.LeftButton);QTest.qWait(20)
    def step(name):evidence['steps'].append(name)
    try:
        QFileDialog.getSaveFileName=lambda *a,**kw:(str(output/'sample.dpx'),'')
        QMessageBox.warning=lambda *a,**kw:QMessageBox.StandardButton.Yes
        prefs=Preferences(QSettings(str(output/'preferences.ini'),QSettings.Format.IniFormat));prefs.apply()
        window=MainWindow(prefs);window.show();QTest.qWait(100)
        window.show_error=lambda code:(_ for _ in ()).throw(RuntimeError('gui_error:'+str(code)))
        if resume:
            assert window.open_project(output/'sample.dpx');wait_for(lambda:window.dataset is not None and not window.jobs.busy)
            assert len(window.project.history())>=2;step('upgraded_project_preserved')
        else:
            click(window.pages['home'].sampleButton);wait_for(lambda:window.dataset is not None and not window.jobs.busy)
            assert window.pages['data'].previewModel.rowCount()==4;step('project_and_csv_preview')
            window.navigate('setup');editor=window.pages['setup'].metricEditor
            scroll=editor.findChild(__import__('PySide6.QtWidgets',fromlist=['QScrollArea']).QScrollArea);scroll.ensureWidgetVisible(editor.confirm)
            editor.confirm.setFocus();QTest.keyClick(editor.confirm,Qt.Key.Key_Space);assert editor.confirm.isChecked()
            window.navigate('run');click(window.pages['run'].startButton);idle()
            assert window.artifact and window.artifact['manifest']['witness_item_count']==2
            assert window.artifact['candidates'][0]['math_reversal_status']=='strict_simpson_reversal';step('m0_strict_witness2')
            window.grab().save(str(output/'overview-m0.png'))
            window.pages['setup'].claimEditor.threshold.setText('0.05');window.navigate('run');click(window.pages['run'].startButton);idle()
            assert window.artifact['manifest']['witness_item_count']==0
            assert len(window.artifact['near_miss']['items'])==2 and all(n['threshold_status']=='boundary_not_flipped' and n['distance_to_opposite_threshold']==0 for n in window.artifact['near_miss']['items']);step('m005_strict_boundary_not_flipped')
            window.pages['setup'].claimEditor.threshold.setText('0.10');window.navigate('run');click(window.pages['run'].startButton);idle()
            assert window.artifact['manifest']['witness_item_count']==0 and len(window.artifact['near_miss']['items'])==2
            assert window.artifact['candidates'][0]['math_reversal_status']=='strict_simpson_reversal';step('m010_strict_witness0_nearmiss2')
            for key in ('evidence','alternatives'):
                window.navigate(key);window.pages[key].sensitive.setChecked(True)
            assert len(window.pages['evidence'].chart_rows)==2;step('charts_match_two_core_strata')
            for key in ('evidence','alternatives','coverage'):
                window.navigate(key);QTest.qWait(100);window.grab().save(str(output/(key+'.png')))
            step('evidence_frontier_coverage_views')
            history=window.pages['history'];history.refresh();window.navigate('history')
            for suffix in ('json','html','md','zip'):
                target=output/('report.'+suffix);QFileDialog.getSaveFileName=lambda *a,_p=target,**kw:(str(_p),'')
                click(history.exportButton);idle();assert target.is_file();step('export_'+suffix)
            window.close();QTest.qWait(100)
            window=MainWindow(prefs);window.show();assert window.open_project(output/'sample.dpx')
            wait_for(lambda:window.dataset is not None and not window.jobs.busy);step('project_reopened')
        history=window.pages['history'];window.navigate('history');history.refresh();click(history.openButton);idle()
        assert window.artifact and window.artifact['manifest']['witness_item_count']==0
        expected=json.loads((output/'report.json').read_text(encoding='utf-8'))
        assert window.artifact==expected;step('canonical_artifact_preserved')
        window.navigate('history');click(history.reproduceButton);idle()
        assert window.project.run(history.selected_id())['reproduction_status']=='matched';step('actual_recalculation_matched')
        window.grab().save(str(output/('upgrade-history.png' if resume else 'history.png')))
        if not resume:
            from importlib.resources import files
            import polars
            assets=files('dataparadox.desktop').joinpath('assets')
            parquet=output/'synthetic.parquet';polars.read_csv(str(assets.joinpath('sample.csv'))).write_parquet(parquet)
            QFileDialog.getSaveFileName=lambda *a,**kw:(str(output/'parquet.dpx'),'');QInputDialog.getText=lambda *a,**kw:('Parquet sample',True)
            window.navigate('home');click(window.pages['home'].newButton)
            QFileDialog.getOpenFileName=lambda *a,**kw:(str(parquet),'');window.navigate('data');click(window.pages['data'].loadButton);idle()
            assert window.dataset['source_format']=='parquet' and window.pages['data'].previewModel.rowCount()==4
            window.navigate('setup');metric=window.pages['setup'].metricEditor;claim=window.pages['setup'].claimEditor
            QFileDialog.getOpenFileName=lambda *a,**kw:(str(assets.joinpath('metric.yaml')),'');metric.import_dialog()
            metric.confirm.setFocus();QTest.keyClick(metric.confirm,Qt.Key.Key_Space);assert metric.confirm.isChecked()
            QFileDialog.getOpenFileName=lambda *a,**kw:(str(assets.joinpath('claim.yaml')),'');claim.import_dialog()
            window.navigate('run');click(window.pages['run'].startButton);idle()
            assert window.artifact['manifest']['witness_item_count']==2;step('parquet_gui_import_config_and_audit')
        import PySide6,polars,scipy,pyqtgraph
        evidence['dependencies']={m.__name__:str(m.__file__) for m in (PySide6,polars,scipy,pyqtgraph)}
        if evidence['frozen']:
            root=Path(sys._MEIPASS).resolve()
            assert all(Path(p).resolve().is_relative_to(root) for p in evidence['dependencies'].values())
            assert Path(sys.executable).parent.joinpath('DataParadoxWorker.exe' if sys.platform=='win32' else 'DataParadoxWorker').is_file()
        evidence['success']=True;code=0
    except Exception:
        evidence['success']=False;evidence['failure']=traceback.format_exc();code=1
        if window:window.grab().save(str(output/'failure.png'))
    finally:
        QFileDialog.getSaveFileName=original_save;QMessageBox.warning=original_warning;QFileDialog.getOpenFileName=original_open;QInputDialog.getText=original_name
        if window:
            window.jobs.shutdown();window.close();QTest.qWait(50)
        (output/('upgrade-acceptance.json' if resume else 'acceptance.json')).write_text(json.dumps(evidence,ensure_ascii=False,indent=2),encoding='utf-8')
    return code
