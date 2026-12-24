"""Input workspace. Heavy input/page actions are dispatched by MainWindow services."""

import json
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout,QFormLayout,QLineEdit,QCheckBox,QFileDialog,QLabel,QPlainTextEdit,QTabWidget,QWidget,QVBoxLayout
from .widgets import Page


class DataPage(Page):
    def __init__(self,window):
        super().__init__(window,'data');self.setAcceptDrops(True)
        actions=QHBoxLayout();self.loadButton=self.button('open_data',self.open_dialog,True);actions.addWidget(self.loadButton)
        self.reconnectButton=self.button('reconnect',self.reconnect);actions.addWidget(self.reconnectButton);actions.addStretch();self.layout.addLayout(actions)
        self.sourceLabel=QLabel('—');self.sourceLabel.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse);self.layout.addWidget(self.sourceLabel)
        self.connectionLabel=self.label('missing');self.layout.addWidget(self.connectionLabel)
        form=QFormLayout();self.separator=QLineEdit(',');self.separator.setMaxLength(1);self.separator.setAccessibleName(self.prefs.text('separator'))
        self.nulls=QLineEdit('NA,NULL,null');form.addRow(self.label('separator'),self.separator);form.addRow(self.label('null_values'),self.nulls)
        self.copyCheck=QCheckBox(self.prefs.text('copy_source'));self.bindings.append((self.copyCheck,'copy_source','setText'));form.addRow(self.copyCheck)
        self.layout.addLayout(form);self.layout.addWidget(self.label('reference_only'))
        self.tabs=QTabWidget();self.previewContainer=QWidget();self.previewLayout=QVBoxLayout(self.previewContainer)
        self.previewLayout.addWidget(self.label('empty'));self.tabs.addTab(self.previewContainer,self.prefs.text('source'))
        self.profileText=QPlainTextEdit();self.profileText.setReadOnly(True);self.profileText.setMaximumBlockCount(10000)
        self.tabs.addTab(self.profileText,self.prefs.text('profile'));self.layout.addWidget(self.tabs,1)
        self.nextButton=self.button('nav.setup',lambda:window.navigate('setup'));self.layout.addWidget(self.nextButton)

    def parse_options(self):return {'separator':self.separator.text() or ',', 'null_values':[v for v in self.nulls.text().split(',') if v!=''],'encoding':'utf8'}

    def open_dialog(self):
        path,_=QFileDialog.getOpenFileName(self,self.prefs.text('open_data'),self.window.settings.output_directory(),'Data (*.csv *.parquet)')
        if path:self.window.request_import(path,self.parse_options(),copy_source=self.copyCheck.isChecked())

    def reconnect(self):
        if not self.window.project:return self.window.show_error('no_project')
        source=self.window.project.source()
        if not source:return self.open_dialog()
        path,_=QFileDialog.getOpenFileName(self,self.prefs.text('reconnect'),'','Data (*.csv *.parquet)')
        if path:self.window.request_import(path,source['parse_options'],expected_fingerprint=source['input_fingerprint'])

    def show_input(self,metadata):
        self.sourceLabel.setText(metadata['source_path']);self.connectionLabel.setText(self.prefs.text('connected'))
        self.profileText.setPlainText(json.dumps(metadata['profile'],ensure_ascii=False,indent=2))
        self.separator.setText(metadata['parse_options']['separator']);self.nulls.setText(','.join(metadata['parse_options']['null_values']))

    def dragEnterEvent(self,event):
        if any(url.isLocalFile() and url.toLocalFile().lower().endswith(('.csv','.parquet')) for url in event.mimeData().urls()):event.acceptProposedAction()

    def dropEvent(self,event):
        paths=[url.toLocalFile() for url in event.mimeData().urls() if url.isLocalFile()]
        if paths:self.window.request_import(paths[0],self.parse_options(),copy_source=self.copyCheck.isChecked());event.acceptProposedAction()

    def retranslate(self):
        super().retranslate()
        if hasattr(self,'tabs'):
            self.tabs.setTabText(0,self.prefs.text('source'));self.tabs.setTabText(1,self.prefs.text('profile'))
