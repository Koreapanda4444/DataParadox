"""Native Qt Widgets shell. Individual pages are registered without owning engine math."""

import argparse
import sys
from PySide6.QtCore import Qt,Signal
from PySide6.QtGui import QAction,QKeySequence
from PySide6.QtWidgets import (QApplication,QMainWindow,QWidget,QVBoxLayout,QHBoxLayout,
    QLabel,QListWidget,QListWidgetItem,QStackedWidget,QFrame,QStatusBar,QMessageBox)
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
        self.setObjectName('desktopWindow')
        self.setWindowTitle(f'DataParadox Desktop {DESKTOP_VERSION}')
        self.resize(1360,900);self.setMinimumSize(960,640)
        from .settings import DesktopSettings,DiagnosticLog
        self.settings=DesktopSettings(self.prefs.settings);self.diagnostic_log=DiagnosticLog();self.diagnostic_log.record('application_started')
        self.project=None;self.dataset=None;self.artifact=None;self.pending_source_path=None
        root=QWidget();outer=QVBoxLayout(root);outer.setContentsMargins(0,0,0,0);outer.setSpacing(0)
        header=QFrame();header.setObjectName('header');top=QHBoxLayout(header)
        self.brand=QLabel('DataParadox');self.brand.setObjectName('brand');top.addWidget(self.brand)
        self.context=QLabel('Local statistical conclusion audit');top.addWidget(self.context,1)
        self.versionLabel=QLabel(f'Desktop {DESKTOP_VERSION} · Artifact 1.7');top.addWidget(self.versionLabel)
        outer.addWidget(header)
        body=QHBoxLayout();body.setSpacing(0)
        self.navigation=QListWidget();self.navigation.setObjectName('navigation');self.navigation.setFixedWidth(224)
        self.navigation.setAccessibleName('Application navigation')
        self.stack=QStackedWidget();self.stack.setObjectName('pages');self.pages={}
        for key,title in PAGES:
            item=QListWidgetItem(title);item.setData(Qt.ItemDataRole.UserRole,key);self.navigation.addItem(item)
            page=QWidget();layout=QVBoxLayout(page);layout.setContentsMargins(28,24,28,24)
            label=QLabel(title);label.setObjectName('pageTitle');layout.addWidget(label)
            note=QLabel('Open a project to begin.');note.setObjectName('emptyState');layout.addWidget(note);layout.addStretch()
            self.pages[key]=page;self.stack.addWidget(page)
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
        self.replace_page('run',RunPage(self));self.jobs=JobManager(self)
        self.jobs.progress.connect(self.pages['run'].on_progress);self.jobs.busyChanged.connect(self.pages['run'].on_busy)
        self.jobs.completed.connect(self._job_completed);self.jobs.failed.connect(self._job_failed)
        self.fileMenu.insertAction(self.exitAction,self.fileMenu.addAction(self.prefs.text('new_project'),self.pages['home'].create_dialog,QKeySequence('Ctrl+N')))
        self.fileMenu.insertAction(self.exitAction,self.fileMenu.addAction(self.prefs.text('open_project'),self.pages['home'].open_dialog,QKeySequence('Ctrl+O')))





    def request_preview(self,request):
        if not self.jobs.busy:self.jobs.start('preview',request)

    def request_import(self,path,parse_options=None,*,expected_fingerprint=None,copy_source=False):
        if not self.project:return self.show_error('no_project')
        if self.jobs.busy:return self.show_error('job_already_running')
        payload={'path':str(path),'parse_options':parse_options or {},'expected_fingerprint':expected_fingerprint,
                 'copy_directory':str(self.project.data_dir/'source_copies') if copy_source else None}
        self.jobs.start('inspect',payload)

    def _job_completed(self,request,result):
        if request.action=='inspect':self.accept_input(result.payload)
        elif request.action=='preview':self.pages['data'].apply_page(result.payload)
        elif hasattr(self,'consume_job_result'):self.consume_job_result(request,result)
        self.diagnostic_log.record('job_completed')

    def _job_failed(self,request,code):
        self.pages['run'].state.setText(self.prefs.state('cancelled' if code=='cancelled' else 'failed')+' · '+code)
        self.pages['run'].bar.setRange(0,1);self.pages['run'].bar.setValue(0)
        if hasattr(self,'consume_job_failure'):self.consume_job_failure(request,code)
        self.diagnostic_log.record('job_cancelled' if code=='cancelled' else 'job_failed')
        if code!='cancelled':self.statusBar().showMessage(self.prefs.text('error')+' · '+code)

    def accept_input(self,metadata):
        self.project.attach_source(metadata['source_path'],metadata['input_fingerprint'],metadata['schema_fingerprint'],metadata['parse_options'],copied=metadata['copied'])
        self.dataset=metadata;self.pages['data'].show_input(metadata);self.diagnostic_log.record('source_verified')
        if hasattr(self.pages['setup'],'set_dataset'):self.pages['setup'].set_dataset(metadata)
        self.navigate('data')

    def project_changed(self):
        source=self.project.source()
        if source:
            self.pages['data'].sourceLabel.setText(source['source_path'])
            self.pages['data'].connectionLabel.setText(self.prefs.text('missing'))

    def show_error(self,code):
        QMessageBox.warning(self,self.prefs.text('error'),self.prefs.text('error')+'\n'+str(code))

    def create_project(self,path,name):
        from .projects import ProjectStore
        try:
            project=ProjectStore.create(path,name);self._set_project(project);self.diagnostic_log.record('project_created')
        except (ValueError,OSError,Exception) as exc:self.show_error(type(exc).__name__);return False
        return True

    def open_project(self,path):
        from .projects import ProjectStore
        try:
            project=ProjectStore(path);project.recover_interrupted();self._set_project(project);self.diagnostic_log.record('project_opened')
        except (ValueError,OSError,Exception) as exc:self.show_error(type(exc).__name__);return False
        return True

    def _set_project(self,project):
        if self.project:self.project.close()
        self.project=project;self.dataset=None;self.artifact=None
        self.settings.remember(project.path);self.context.setText(project.get('name'))
        self.pages['home'].refresh();self.navigate('data')
        if hasattr(self,'project_changed'):self.project_changed()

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
        if hasattr(self,'jobs'):self.jobs.shutdown()
        if self.project:self.project.close();self.project=None
        self.diagnostic_log.record('application_closed');event.accept()

    def retranslate(self):
        for i,(key,_) in enumerate(PAGES):
            self.navigation.item(i).setText(self.prefs.text('nav.'+key))
            title=self.pages[key].findChild(QLabel,'pageTitle')
            if title:title.setText(self.prefs.text('nav.'+key))
            note=self.pages[key].findChild(QLabel,'emptyState')
            if note:note.setText(self.prefs.text('empty'))
        if not self.project:self.context.setText(self.prefs.text('tagline'))
        self.fileMenu.setTitle(self.prefs.text('file'));self.helpMenu.setTitle(self.prefs.text('help'))
        self.exitAction.setText(self.prefs.text('exit'));self.aboutAction.setText(self.prefs.text('about'))
        self.statusBar().showMessage(self.prefs.text('ready'))

    def _select(self,row):
        if row>=0:
            self.stack.setCurrentIndex(row);self.pageChanged.emit(PAGES[row][0])

    def navigate(self,key):
        self.navigation.setCurrentRow([k for k,_ in PAGES].index(key))

    def replace_page(self,key,page):
        index=[k for k,_ in PAGES].index(key);old=self.pages[key]
        self.stack.removeWidget(old);old.deleteLater();self.stack.insertWidget(index,page);self.pages[key]=page
        self.stack.setCurrentIndex(self.navigation.currentRow())

    def show_about(self):
        QMessageBox.information(self,'DataParadox Desktop',f'Desktop {DESKTOP_VERSION}\nArtifact schema 1.7\nLocal processing. Causality is not established.')


def main(argv=None):
    parser=argparse.ArgumentParser(prog='dataparadox-desktop');parser.add_argument('--version',action='store_true')
    args=parser.parse_args(argv)
    if args.version:print(DESKTOP_VERSION);return 0
    app=QApplication.instance() or QApplication(sys.argv[:1])
    app.setApplicationName('DataParadox Desktop');app.setOrganizationName('DataParadox')
    app.setApplicationVersion(DESKTOP_VERSION)
    prefs=Preferences();prefs.apply()
    window=MainWindow(prefs);window.show()
    return app.exec()
