"""Native Qt Widgets shell. Individual pages are registered without owning engine math."""

import argparse
import sys
from PySide6.QtCore import Qt,Signal,QLockFile,QFileSystemWatcher,QTimer
from PySide6.QtGui import QAction,QKeySequence,QIcon
from pathlib import Path
from PySide6.QtWidgets import (QApplication,QMainWindow,QWidget,QVBoxLayout,QHBoxLayout,
    QStyle,QToolButton,QSizePolicy,QLabel,QListWidget,QListWidgetItem,QStackedWidget,QFrame,QStatusBar,QMessageBox,QScrollArea)
from . import DESKTOP_VERSION
from .i18n import Preferences

PAGES=[('home','Projects'),('data','Data workspace'),('setup','Analysis setup'),('run','Run center'),
       ('overview','Results overview'),('evidence','Evidence explorer'),('alternatives','Alternatives'),
       ('coverage','Coverage & validity'),('history','History & reports'),('settings','Settings & help')]


class MainWindow(QMainWindow):
    pageChanged=Signal(str)

    def __init__(self,prefs=None):
        super().__init__()
        self.prefs=prefs or Preferences()
        self.setObjectName('desktopWindow');self.setWindowIcon(QIcon(str(Path(__file__).parent/'assets/dataparadox.svg')));QApplication.instance().setWindowIcon(self.windowIcon())
        self.setWindowTitle(f'DataParadox Desktop {DESKTOP_VERSION}')
        self.resize(1360,900);self.setMinimumSize(640,480);self._rail_requested=False
        from .settings import DesktopSettings,DiagnosticLog
        self.settings=DesktopSettings(self.prefs.settings);self.diagnostic_log=DiagnosticLog();self.diagnostic_log.record('application_started')
        self.project=None;self.dataset=None;self.artifact=None;self.pending_source_path=None;self.project_lock=None;self.pending_project_lock=None;self._close_after_job=False;self.active_run_id=None;self.displayed_run_id=None;self.last_error=None;self.presenter=None
        self.sourceWatcher=QFileSystemWatcher(self);self.sourceWatcher.fileChanged.connect(self._source_changed)
        root=QWidget();outer=QVBoxLayout(root);outer.setContentsMargins(0,0,0,0);outer.setSpacing(0)
        header=QFrame();header.setObjectName('header');top=QHBoxLayout(header)
        self.navToggle=QToolButton();self.navToggle.setText('☰');self.navToggle.setAccessibleName('Navigation');self.navToggle.clicked.connect(self.toggle_navigation);top.addWidget(self.navToggle)
        self.brand=QLabel('DataParadox');self.brand.setObjectName('brand');top.addWidget(self.brand)
        self.context=QLabel('Local statistical conclusion audit');self.context.setWordWrap(True);self.context.setMinimumWidth(0);top.addWidget(self.context,1)
        self.versionLabel=QLabel(f'Desktop {DESKTOP_VERSION} · Artifact 1.7');self.versionLabel.hide()
        outer.addWidget(header)
        body=QHBoxLayout();body.setSpacing(0)
        self.navigation=QListWidget();self.navigation.setObjectName('navigation');self.navigation.setFixedWidth(224)
        self.navigation.setAccessibleName('Application navigation');self.navigation.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.stack=QStackedWidget();self.stack.setObjectName('pages');self.pages={}
        for key,title in PAGES:
            item=QListWidgetItem(title);item.setData(Qt.ItemDataRole.UserRole,key);self.navigation.addItem(item)
            page=QWidget();layout=QVBoxLayout(page);layout.setContentsMargins(28,24,28,24)
            label=QLabel(title);label.setObjectName('pageTitle');layout.addWidget(label)
            note=QLabel('Open a project to begin.');note.setObjectName('emptyState');layout.addWidget(note);layout.addStretch()
            self.pages[key]=page;self.stack.addWidget(self.page_container(page))
        body.addWidget(self.navigation);body.addWidget(self.stack,1);outer.addLayout(body,1)
        self.setCentralWidget(root);self.setStatusBar(QStatusBar());self.statusBar().showMessage('Ready · No remote upload')
        self.navigation.currentRowChanged.connect(self._select)
        self.navigation.setCurrentRow(0)
        self.fileMenu=self.menuBar().addMenu('File');self.exitAction=self.fileMenu.addAction('Exit',self.close,QKeySequence('Ctrl+Q'))
        self.helpMenu=self.menuBar().addMenu('Help');self.aboutAction=self.helpMenu.addAction('About',self.show_about)
        self.prefs.changed.connect(self.retranslate);self.retranslate()
        from .home import HomePage
        from .settings_page import SettingsPage
        self.replace_page('home',HomePage(self));self.replace_page('settings',SettingsPage(self))
        from .data_page import DataPage
        self.replace_page('data',DataPage(self))
        from .setup_page import SetupPage
        self.replace_page('setup',SetupPage(self))
        from .run_page import RunPage
        from .jobs import JobManager
        self.replace_page('run',RunPage(self))
        from .overview import OverviewPage
        self.replace_page('overview',OverviewPage(self))
        from .evidence_page import EvidencePage
        self.replace_page('evidence',EvidencePage(self))
        from .alternatives_page import AlternativesPage
        self.replace_page('alternatives',AlternativesPage(self))
        from .coverage_page import CoveragePage
        self.replace_page('coverage',CoveragePage(self))
        from .history_page import HistoryPage
        self.replace_page('history',HistoryPage(self));self.jobs=JobManager(self);self.jobs.busyChanged.connect(self.pages['data'].excelPanel.set_busy);self.jobs.busyChanged.connect(self.pages['data'].qualityPanel.set_busy)
        self.jobs.progress.connect(self.pages['run'].on_progress);self.jobs.busyChanged.connect(self.pages['run'].on_busy)
        self.jobs.completed.connect(self._job_completed);self.jobs.failed.connect(self._job_failed)
        from .widgets import EmptyState
        for key in ('overview','evidence','alternatives','coverage'):
            page=self.pages[key];page.emptyState=EmptyState(self.prefs,'no_result','nav.setup',lambda:self.navigate('setup'),page)
            page.layout.insertWidget(1,page.emptyState)
        icons=('SP_DirHomeIcon','SP_FileIcon','SP_FileDialogDetailedView','SP_MediaPlay','SP_ComputerIcon','SP_FileDialogContentsView','SP_FileDialogListView','SP_MessageBoxInformation','SP_DialogSaveButton','SP_FileDialogInfoView')
        for index,(key,_) in enumerate(PAGES):
            self.navigation.item(index).setIcon(self.style().standardIcon(getattr(QStyle.StandardPixmap,icons[index])))
            action=QAction(self);action.setShortcut(QKeySequence('Alt+'+str((index+1)%10)));action.triggered.connect(lambda checked=False,key=key:self.navigate(key));self.addAction(action)
        self.newAction=self.fileMenu.addAction(self.prefs.text('new_project'),self.pages['home'].create_dialog,QKeySequence('Ctrl+N'));self.fileMenu.insertAction(self.exitAction,self.newAction)
        self.openAction=self.fileMenu.addAction(self.prefs.text('open_project'),self.pages['home'].open_dialog,QKeySequence('Ctrl+O'));self.fileMenu.insertAction(self.exitAction,self.openAction)







    def display_artifact(self,artifact):
        previous=getattr(self,'artifact',None)
        if previous is None or previous.get('run',{}).get('run_id',previous.get('run_id'))!=artifact.get('run',{}).get('run_id',artifact.get('run_id')) or previous is not artifact:
            from PySide6.QtCore import QSignalBlocker
            for key in ('evidence','alternatives'):
                page=self.pages[key];block=QSignalBlocker(page.sensitive);page.sensitive.setChecked(False);del block;page.sensitivity_confirmed=False
            evidence=self.pages['evidence'];block=QSignalBlocker(evidence.groupFilter);evidence.groupFilter.clear();del block
        for key in ('overview','evidence','alternatives','coverage'):
            state=getattr(self.pages[key],'emptyState',None)
            if state:state.hide()
        from .presentation import ResultPresenter
        self.artifact=artifact;self.presenter=ResultPresenter(artifact,trusted_worker=True);self.refresh_result_views();self.pages['history'].update_export_options();self.navigate('overview')

    def refresh_result_views(self):
        if not self.presenter:return
        for key in ('overview','evidence','alternatives','coverage'):
            page=self.pages[key]
            if hasattr(page,'set_presenter'):page.set_presenter(self.presenter)

    def start_analysis(self):
        from .protocol import AnalysisPayload
        from dataparadox.identity import fingerprint
        if not self.project:return self.show_error('no_project')
        if not self.dataset or self.dataset.get('source_status')!='connected':return self.show_error('no_source')
        if self.jobs.busy:return self.show_error('job_already_running')
        setup=self.pages['setup'];run=self.pages['run'];mode=run.mode.currentData()
        try:
            metric=None if (mode=='scan' and run.autoSafe.isChecked()) or mode in ('trend','conditional','ranking','multiple_testing') else setup.metricEditor.metric_spec()
            claim=setup.claimEditor.claim_spec(metric) if mode=='audit' else None
            config=({'split_columns':[setup.claimEditor.splits.item(i).text() for i in range(setup.claimEditor.splits.count()) if setup.claimEditor.splits.item(i).checkState()==Qt.CheckState.Checked] or None} if mode=='scan' else setup.advancedEditor.configuration(mode))
            source={key:self.dataset[key] for key in ('source_path','input_fingerprint','parse_options')}
            payload=AnalysisPayload(source=source,mode=mode,metric=metric,claim=claim,policy=run.policy(),config=config)
            if metric:self.project.save_configuration('metric',metric.model_dump(),confirmed=True)
            if claim:self.project.save_configuration('claim',claim.model_dump(),confirmed=True)
            self.project.save_configuration('policy',payload.policy.model_dump(),confirmed=True);self.project.save_configuration('mode',mode,confirmed=True);self.project.set('scan_auto_safe',mode=='scan' and run.autoSafe.isChecked())
            if mode not in ('audit','scan'):self.project.save_configuration('advanced',{'mode':mode,'configuration':config},confirmed=True)
            self.active_run_id=self.project.begin_run(mode,self.dataset['input_fingerprint'],fingerprint(payload.model_dump()))
            self.jobs.start('analyze',payload.model_dump(),project_path=str(self.project.path),run_id=self.active_run_id)
            self.diagnostic_log.record('job_started');self.navigate('run')
        except Exception as exc:self.last_error=type(exc).__name__;self.show_error('confirm_required' if not setup.metricEditor.confirm.isChecked() and mode in ('audit','scan') else type(exc).__name__)

    def consume_job_result(self,request,result):
        if request.action=='analyze':
            self.artifact=result.payload;self.displayed_run_id=request.run_id;self.active_run_id=None
            if hasattr(self,'display_artifact'):self.display_artifact(result.payload)
            else:self.navigate('overview')
            self.pages['history'].refresh(request.run_id)

    def consume_job_failure(self,request,code):
        self.last_error=code
        if request.action=='reproduce' and self.project:
            self.project.record_reproduction(request.payload['run_id'],{'reproduction_status':'blocked','reason_code':code});self.pages['history'].refresh()
        if request.action=='analyze' and request.run_id and self.project:
            stored=self.project.run(request.run_id)
            if stored['status'] in ('completed','partial') and stored['artifact_path']:
                self.last_error='canonical_saved_delivery_interrupted'
            else:self.project.finish_run(request.run_id,'cancelled' if code=='cancelled' else 'failed')
            self.active_run_id=None;self.pages['history'].refresh()

    def request_preview(self,request):
        if not self.jobs.busy:self.jobs.start('preview',request)

    def request_import(self,path,parse_options=None,*,expected_fingerprint=None,copy_source=False,input_version_id=None):
        if not self.project:return self.show_error('no_project')
        if self.jobs.busy:return self.show_error('job_already_running')
        if Path(path).suffix.lower() in ('.xlsx','.xls','.xlsm'):
            self.navigate('data');self.pages['data'].tabs.setCurrentWidget(self.pages['data'].excelPanel);self.pages['data'].excelPanel.clear();self.jobs.start('excel_inspect',{'source_path':str(path)});return
        payload={'path':str(path),'parse_options':parse_options or {},'expected_fingerprint':expected_fingerprint,
                 'copy_directory':str(self.project.data_dir/'source_copies') if copy_source else None}
        if input_version_id:payload.update(input_version_id=input_version_id,project_path=str(self.project.path))
        self.jobs.start('inspect',payload)

    def _job_completed(self,request,result):
        self.last_error=None
        if request.action=='project_open':
            from .projects import ProjectStore
            project=ProjectStore(result.payload['path'],migrate=False,check_integrity=False);project.recover_interrupted()
            self._set_project(project,self.pending_project_lock);self.pending_project_lock=None
            source=project.source()
            if source:self.request_import(source['source_path'],source['parse_options'],expected_fingerprint=source['input_fingerprint'],input_version_id=source.get('input_version_id'))
        elif request.action=='artifact_read':
            self.displayed_run_id=request.payload['run_id'];self.display_artifact(result.payload)
        elif request.action=='reproduce':
            if self.project:self.project.record_reproduction(request.payload['run_id'],result.payload)
            self.pages['history'].refresh();self.navigate('history')
        elif request.action in ('export','bundle_reproduce'):
            import json
            self.pages['history'].refresh();self.pages['history'].result.setText(json.dumps(result.payload,ensure_ascii=False));self.navigate('history')
        elif request.action=='quality':self.pages['data'].qualityPanel.accept(result.payload)
        elif request.action=='excel_inspect':self.pages['data'].excelPanel.accept_metadata(result.payload)
        elif request.action=='excel_preview':self.pages['data'].excelPanel.accept_preview(result.payload)
        elif request.action in ('inspect','excel_commit'):self.accept_input(result.payload)
        elif request.action=='preview':self.pages['data'].apply_page(result.payload)
        elif request.action=='holdout':
            self.pages['coverage'].accept_holdout(result.payload)
            if self.project:self.project.set('last_holdout_result',result.payload)
        elif hasattr(self,'consume_job_result'):self.consume_job_result(request,result)
        self.diagnostic_log.record('job_completed')
        if self._close_after_job:QTimer.singleShot(0,self.close)

    def _job_failed(self,request,code):
        if request.action=='excel_commit' and self.project:
            version=self.project.input_version(request.job_id)
            if version and self.project.get('active_input_version_id')==request.job_id:
                self.statusBar().showMessage(self.prefs.text('input_saved_delivery_interrupted'))
                source=self.project.source();self.request_import(source['source_path'],source['parse_options'],expected_fingerprint=source['input_fingerprint'],input_version_id=version['id']);return
        if request.action.startswith('excel_'):self.pages['data'].excelPanel.show_failure(code)
        if request.action=='project_open' and self.pending_project_lock:self.pending_project_lock.unlock();self.pending_project_lock=None
        self.pages['run'].state.setText(self.prefs.state('cancelled' if code=='cancelled' else 'failed')+' · '+code)
        self.pages['run'].bar.setRange(0,1);self.pages['run'].bar.setValue(0)
        if hasattr(self,'consume_job_failure'):self.consume_job_failure(request,code)
        self.diagnostic_log.record('job_cancelled' if code=='cancelled' else 'job_failed')
        if self.last_error=='canonical_saved_delivery_interrupted':self.statusBar().showMessage(self.prefs.text('canonical_preserved'))
        elif code!='cancelled':
            from .i18n import STRINGS
            message=self.prefs.text('error.'+code) if 'error.'+code in STRINGS else self.prefs.text('error')+' · '+code
            self.statusBar().showMessage(message)
        if self._close_after_job:QTimer.singleShot(0,self.close)

    def accept_input(self,metadata):
        version_id=metadata.get('input_version_id')
        if version_id:
            version=self.project.input_version(version_id)
            if not version or self.project.get('active_input_version_id')!=version_id or version['input_fingerprint']!=metadata['input_fingerprint']:return self.show_error('input_lineage_blocked')
        else:self.project.attach_source(metadata['source_path'],metadata['input_fingerprint'],metadata['schema_fingerprint'],metadata['parse_options'],copied=metadata['copied'])
        self.clear_result_views()
        previous=self.project.get('last_confirmed_source')
        if previous and previous!=metadata['input_fingerprint']:
            value,_=self.project.configuration('metric')
            if value:self.project.save_configuration('metric',value,confirmed=False)
        self.project.set('last_confirmed_source',metadata['input_fingerprint'])
        self.pages["data"].qualityPanel.clear()
        self.dataset=metadata
        paths=self.sourceWatcher.files()
        if paths:self.sourceWatcher.removePaths(paths)
        self.sourceWatcher.addPath(metadata['source_path'])
        self.pages['data'].show_input(metadata);self.diagnostic_log.record('source_verified')
        if hasattr(self.pages['setup'],'set_dataset'):self.pages['setup'].set_dataset(metadata)
        self.restore_run_configuration();self.navigate('data')
        if version_id:self.pages['data'].tabs.setCurrentWidget(self.pages['data'].previewContainer)
        self.pages['data'].excelPanel.set_busy(self.jobs.busy);self.pages['data'].qualityPanel.set_busy(self.jobs.busy)

    def restore_run_configuration(self):
        if not self.project:return
        policy,_=self.project.configuration('policy');mode,_=self.project.configuration('mode');advanced,_=self.project.configuration('advanced')
        run=self.pages['run']
        if policy:run.load_policy(policy)
        run.autoSafe.setChecked(bool(self.project.get('scan_auto_safe',False)))
        if mode:run.mode.setCurrentIndex(run.mode.findData(mode))
        if advanced:self.pages['setup'].advancedEditor.load_definition(advanced['mode'],advanced['configuration'])

    def project_changed(self):
        source=self.project.source()
        if source:
            self.pages['data'].sourceLabel.setText(source['source_path'])
            self.pages['data'].connectionLabel.setText(self.prefs.text('reference_pending'))

    def show_error(self,code):
        QMessageBox.warning(self,self.prefs.text('error'),self.prefs.text('error')+'\n'+str(code))

    def create_project(self,path,name):
        from .projects import ProjectStore
        if self.jobs.busy:return False
        from pathlib import Path
        Path(path).parent.mkdir(parents=True,exist_ok=True)
        lock=QLockFile(str(path)+'.session.lock');lock.setStaleLockTime(0)
        if not lock.tryLock(0):return False
        try:
            project=ProjectStore.create(path,name);self._set_project(project,lock);self.diagnostic_log.record('project_created')
        except Exception as exc:lock.unlock();self.show_error(type(exc).__name__);return False
        return True

    def open_project(self,path):
        from pathlib import Path
        if self.jobs.busy:return False
        if self.project and Path(path).absolute()==self.project.path:return True
        lock=QLockFile(str(Path(path).absolute())+'.session.lock');lock.setStaleLockTime(0)
        if not lock.tryLock(0):self.statusBar().showMessage(self.prefs.text('error')+' · project_in_use');return False
        self.pending_project_lock=lock;self.jobs.start('project_open',{'path':str(path)})
        return True

    def _set_project(self,project,lock=None):
        if self.project:self.project.close()
        if self.project_lock:self.project_lock.unlock()
        self.project_lock=lock;self.project=project;self.dataset=None;self.artifact=None;self.presenter=None;self.displayed_run_id=None
        if self.sourceWatcher.files():self.sourceWatcher.removePaths(self.sourceWatcher.files())
        self.clear_result_views()
        self.pages['history'].refresh();self.pages['data'].clear_input()
        from dataparadox.contracts import ScanPolicy
        self.pages['setup'].clear_input();self.pages['run'].mode.setCurrentIndex(0);self.pages['run'].autoSafe.setChecked(False);self.pages['run'].load_policy(ScanPolicy.model_validate(self.settings.budget()).model_dump());self.pages['run'].mode_changed()
        run=self.pages['run'];run.events=[];run.eventModel.replace(run.eventModel.headers,[]);run.bar.setRange(0,1);run.bar.setValue(0);run.state.setText(self.prefs.text('ready'));self.pages['history'].result.clear();self.last_error=None
        holdout=project.get('last_holdout_result')
        if holdout:self.pages['coverage'].accept_holdout(holdout|{'ledger_integrity_status':'not_rechecked_since_open'})
        self.settings.remember(project.path);self.context.setText(project.get('name'))
        self.pages['home'].refresh();self.navigate('data')
        if hasattr(self,'project_changed'):self.project_changed()

    def clear_result_views(self):
        self.artifact=None;self.presenter=None;self.displayed_run_id=None
        for key in ('overview','evidence','alternatives','coverage'):
            state=getattr(self.pages[key],'emptyState',None)
            if state:state.show()
        # Keep native Views/Scenes alive across project switches; clear only their data.
        overview=self.pages['overview'];overview.presenter=None;overview.analysisChoice.clear();overview.countModel.replace([],[]);overview.banner.setText(self.prefs.text('no_result'))
        for card in overview.cards.values():card.set_content('','—')
        for label in (overview.conclusion,overview.effect,overview.observed,overview.threshold,overview.explanation):label.clear();label.setToolTip('');label.setAccessibleDescription('')
        overview.explanations=[]
        evidence=self.pages['evidence'];evidence.presenter=None;evidence.current_candidate=None;evidence.chart_rows=[];evidence.findingModel.replace([],[]);evidence.linkTree.clear();evidence.candidateChoice.clear();evidence.detailTree.clear();evidence.clear_charts();evidence.sensitive.setChecked(False);evidence.sensitivity_confirmed=False
        for model in evidence.models.values():model.replace([],[])
        evidence.visible_groups=[];evidence.selected_group_id=None;evidence.groupHighlight=None;evidence.groupCount.setText('—');evidence.compositionSummary.clear()
        from PySide6.QtCore import QSignalBlocker
        block=QSignalBlocker(evidence.groupFilter);evidence.groupFilter.clear();del block
        alternatives=self.pages['alternatives'];alternatives.presenter=None;alternatives.minimumModel.replace([],[]);alternatives.status.setText(self.prefs.state('not_evaluated'));alternatives.sensitive.setChecked(False);alternatives.sensitivity_confirmed=False
        for model in alternatives.models.values():model.replace([],[])
        alternatives.render();alternatives.emptyNotice.clear();alternatives.revise.hide()
        coverage=self.pages['coverage'];coverage.presenter=None;coverage.status.setText(self.prefs.text('no_result'))
        for tree in coverage.trees.values():tree.clear()
        coverage.accountModel.replace([],[]);coverage.frameModel.replace([],[])
        for label in coverage.primary.values():label.clear()
        coverage.holdoutDetail.clear();coverage.ledgerModel.replace([],[]);coverage.ledgerPath.clear();coverage.ledgerId.clear();coverage.holdoutStatus.setText(self.prefs.state('not_validated'))

    def _source_changed(self,path):
        from pathlib import Path
        if self.dataset and Path(path).absolute()==Path(self.dataset['source_path']).absolute():
            self.dataset['source_status']='stale' if Path(path).is_file() else 'missing'
            self.pages['data'].connectionLabel.setText(self.prefs.text(self.dataset['source_status']))
            self.pages['data'].previewModel.replace([],[])
            self.diagnostic_log.record('source_changed')
            if self.jobs.busy:self.jobs.abort('input_changed')

    def load_sample_project(self,path):
        from importlib.resources import files
        from dataparadox.configuration import load_config
        if not self.create_project(path,'Simpson sample'):return False
        assets=files('dataparadox.desktop').joinpath('assets')
        self.project.save_configuration('metric',load_config(str(assets.joinpath('metric.yaml'))),confirmed=False)
        self.project.save_configuration('claim',load_config(str(assets.joinpath('claim.yaml'))),confirmed=True)
        self.pending_source_path=str(assets.joinpath('sample.csv'))
        if hasattr(self,'request_import'):self.request_import(self.pending_source_path)
        return True

    def closeEvent(self,event):
        if hasattr(self,'jobs') and self.jobs.busy:
            if not self._close_after_job:
                answer=QMessageBox.question(self,self.prefs.text('exit'),self.prefs.text('confirm_exit'))
                if answer!=QMessageBox.StandardButton.Yes:event.ignore();return
                self._close_after_job=True;self.jobs.cancel()
            event.ignore();return
        if self.project:self.project.close();self.project=None
        if self.project_lock:self.project_lock.unlock();self.project_lock=None
        if self.pending_project_lock:self.pending_project_lock.unlock();self.pending_project_lock=None
        self.detach_view_models()
        self.diagnostic_log.record('application_closed');event.accept()

    def detach_view_models(self):
        """Detach Python virtual models while every native view is still alive."""
        from PySide6.QtCore import QSignalBlocker
        from PySide6.QtWidgets import QTableView
        from .models import ReadOnlyTableModel
        self._closing_models=[]
        for table in self.findChildren(QTableView):
            model=table.model()
            if not isinstance(model,ReadOnlyTableModel):continue
            selection=table.selectionModel()
            block=QSignalBlocker(selection) if selection else None
            table.setModel(None)
            model.setParent(self)
            self._closing_models.append(model)
            if block is not None:del block

    def retranslate(self):
        for i,(key,_) in enumerate(PAGES):
            self.navigation.item(i).setText(self.prefs.text('nav.'+key))
            title=self.pages[key].findChild(QLabel,'pageTitle')
            if title:title.setText(self.prefs.text('nav.'+key))
            note=self.pages[key].findChild(QLabel,'emptyState')
            if note:note.setText(self.prefs.text('empty'))
        if not self.project:self.context.setText(self.prefs.text('tagline'))
        if hasattr(self,'newAction'):self.newAction.setText(self.prefs.text('new_project'));self.openAction.setText(self.prefs.text('open_project'))
        self.fileMenu.setTitle(self.prefs.text('file'));self.helpMenu.setTitle(self.prefs.text('help'))
        self.exitAction.setText(self.prefs.text('exit'));self.aboutAction.setText(self.prefs.text('about'))
        self.statusBar().showMessage(self.prefs.text('ready'));self.adapt_navigation()

    def toggle_navigation(self):
        self._rail_requested=not self._rail_requested;self.adapt_navigation()

    def resizeEvent(self,event):
        super().resizeEvent(event)
        if hasattr(self,'navigation'):self.adapt_navigation()

    def adapt_navigation(self):
        compact=self._rail_requested or self.width()<1100
        self.navigation.setFixedWidth(64 if compact else 200)
        for index,(key,_) in enumerate(PAGES):
            item=self.navigation.item(index);text=self.prefs.text('nav.'+key)
            item.setText('' if compact else text);item.setToolTip(text)
        self.navToggle.setToolTip(self.prefs.text('navigation'))

    def _select(self,row):
        if row>=0:
            self.stack.setCurrentIndex(row);self.pageChanged.emit(PAGES[row][0])

    def navigate(self,key):
        self.navigation.setCurrentRow([k for k,_ in PAGES].index(key))

    @staticmethod
    def page_container(page):
        scroll=QScrollArea();scroll.setWidgetResizable(True);scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff);page.setMinimumWidth(0);page.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Preferred);scroll.setFrameShape(QFrame.Shape.NoFrame);scroll.setWidget(page)
        return scroll

    def replace_page(self,key,page):
        index=[k for k,_ in PAGES].index(key);old=self.stack.widget(index)
        self.stack.removeWidget(old);old.deleteLater();self.stack.insertWidget(index,self.page_container(page));self.pages[key]=page
        self.stack.setCurrentIndex(self.navigation.currentRow())

    def show_about(self):
        QMessageBox.information(self,'DataParadox Desktop',f'Desktop {DESKTOP_VERSION}\nArtifact schema 1.7\nLocal processing. Causality is not established.')


def main(argv=None):
    parser=argparse.ArgumentParser(prog='dataparadox-desktop');parser.add_argument('--version',action='store_true');parser.add_argument('--acceptance',metavar='OUTPUT_DIRECTORY');parser.add_argument('--resume',action='store_true')
    args=parser.parse_args(argv)
    if args.version:print(DESKTOP_VERSION);return 0
    app=QApplication.instance() or QApplication(sys.argv[:1])
    app.setApplicationName('DataParadox Desktop');app.setOrganizationName('DataParadox')
    app.setApplicationVersion(DESKTOP_VERSION)
    if args.acceptance:
        from .acceptance import run_acceptance
        return run_acceptance(args.acceptance,resume=args.resume)
    prefs=Preferences();prefs.apply()
    window=MainWindow(prefs);window.show()
    return app.exec()
