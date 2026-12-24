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
            def exercise(mode,source,configuration,profile,metric_definition=None):
                if source:
                    QFileDialog.getOpenFileName=lambda *a,**kw:(str(source),'');window.navigate('data');click(window.pages['data'].loadButton);idle()
                if metric_definition:
                    metric_file=output/'mode-metric.json';metric_file.write_text(json.dumps(metric_definition),encoding='utf-8')
                    QFileDialog.getOpenFileName=lambda *a,**kw:(str(metric_file),'');window.pages['setup'].metricEditor.import_dialog()
                    confirm=window.pages['setup'].metricEditor.confirm;confirm.setFocus();QTest.keyClick(confirm,Qt.Key.Key_Space);assert confirm.isChecked()
                if mode not in ('scan','audit'):
                    config_file=output/'mode-configuration.json';config_file.write_text(json.dumps({'mode':mode,'configuration':configuration}),encoding='utf-8')
                    QFileDialog.getOpenFileName=lambda *a,**kw:(str(config_file),'');window.pages['setup'].advancedEditor.import_dialog()
                combo=window.pages['run'].mode;combo.setCurrentIndex(combo.findData(mode));window.navigate('run');click(window.pages['run'].startButton);idle()
                assert window.last_error is None,window.last_error
                assert window.artifact.get('artifact_profile')==profile and window.artifact['causal_status']=='not_established';step('gui_mode_'+mode)
                assert window.last_error is None,window.last_error
            rate=json.loads(json.dumps(window.artifact['metric_spec']))
            timed=output/'synthetic-time.csv';timed.write_text('method,difficulty,admitted_count,applicants_count,time\nA,easy,90,100,2026-01-01\nB,easy,70,100,2026-01-01\nA,hard,20,100,2026-02-01\nB,hard,30,100,2026-02-01\n',encoding='utf-8')
            temporal={'time_column':'time','input_timezone':'Asia/Seoul','baseline_start':'2026-01-01','baseline_end_exclusive':'2026-03-01','minimum_window_days':1,'minimum_support':'1','missing_time_policy':'defer','baseline_population_filters':[],
                      'windows':[{'window_id':'feb','start':'2026-02-01','end_exclusive':'2026-03-01'}]}
            exercise('time_windows',timed,temporal,'temporal_analysis',rate)
            assert window.artifact['windows'][0]['sign_changed']
            exercise('aggregation',None,{'temporal_spec':temporal,'frequencies':['day','month']},'aggregation_analysis')
            exercise('missingness',None,{'scenarios':[{'scenario_id':'observed','complete_case_columns':['difficulty'],'filters':[]}],'baseline_filters':[]},'missingness_analysis')
            exercise('small_sample',None,{'split_column':'difficulty','warning_below':30},'small_sample_analysis')
            exercise('scan',None,{},'scan');assert window.artifact['claim_registration_status']=='not_registered_exploratory_scan'
            import math
            from datetime import date,timedelta
            trend=output/'synthetic-trend.csv';trend.write_text('time,x,y\n'+''.join(f'{date(2026,1,1)+timedelta(days=i)},{i+math.sin(i*.8)},{i+math.cos(i*1.3)}\n' for i in range(40)),encoding='utf-8')
            exercise('trend',trend,{'time_column':'time','x_column':'x','y_column':'y','input_timezone':'Asia/Seoul','minimum_observations':8,'require_regular_time':True,'missing_policy':'defer','correlation_reduction_threshold':.3},'trend_analysis')
            assert window.artifact['validation_status']=='blocked_missing_design'
            joint=output/'synthetic-joint.csv';joint.write_text('disease,test,count\n1,1,90\n1,0,10\n0,1,90\n0,0,810\n',encoding='utf-8')
            conditional={'event_a_column':'disease','event_b_column':'test','event_a_positive_label':'1','event_a_negative_label':'0','event_b_positive_label':'1','event_b_negative_label':'0',
                         'event_a_definition':'synthetic disease','event_b_definition':'synthetic test','observation_unit':'synthetic person','count_column':'count','semantics_confirmed':True}
            exercise('conditional',joint,conditional,'conditional_probability_analysis');assert window.artifact['probabilities']['P_A_given_B']['value']==.5
            means=output/'synthetic-mean.csv';means.write_text('group,value\nA,1\nA,1\nA,1\nA,100\nB,2\nB,2\nB,2\nB,2\n',encoding='utf-8')
            mean_metric={'metric_id':'synthetic_mean','kind':'arithmetic_mean','grain':'individual','comparison_column':'group','comparison_levels':['A','B'],'value_column':'value','unit':'points','semantics_status':'confirmed'}
            exercise('influence',means,{},'influence_analysis',mean_metric)
            exercise('ranking',None,{'baseline':{'A':1,'B':2},'scenarios':{'review':{'A':2,'B':1}},'post_hoc':True},'ranking_analysis')
            exercise('multiple_testing',None,{'tests':[{'test_id':'one','pvalue':.01}],'declared_ids':['one'],'method':'holm','predeclared':True},'testing_analysis')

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
