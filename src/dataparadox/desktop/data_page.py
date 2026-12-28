"""Input workspace. Heavy input/page actions are dispatched by MainWindow services."""

import json
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout,QFormLayout,QLineEdit,QCheckBox,QFileDialog,QLabel,QPlainTextEdit,QTabWidget,QWidget,QVBoxLayout,QTableView,QComboBox,QSpinBox
from .widgets import Page


class DataPage(Page):
    def __init__(self,window):
        super().__init__(window,'data');self.setAcceptDrops(True)
        actions=QHBoxLayout();self.loadButton=self.button('open_data',self.open_dialog,True);actions.addWidget(self.loadButton)
        self.reconnectButton=self.button('reconnect',self.reconnect);actions.addWidget(self.reconnectButton);actions.addStretch();self.layout.addLayout(actions)
        self.sourceLabel=QLabel('—');self.sourceLabel.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse);self.layout.addWidget(self.sourceLabel)
        self.connectionLabel=QLabel(self.prefs.text('no_input_selected'));self.layout.addWidget(self.connectionLabel)
        self.csvOptions=QWidget();form=QFormLayout(self.csvOptions);self.separator=QLineEdit(',');self.separator.setMaxLength(1);self.separator.setAccessibleName(self.prefs.text('separator'))
        self.nulls=QLineEdit('NA,NULL,null');form.addRow(self.label('separator'),self.separator);form.addRow(self.label('null_values'),self.nulls)
        self.copyCheck=QCheckBox(self.prefs.text('copy_source'));self.bindings.append((self.copyCheck,'copy_source','setText'));form.addRow(self.copyCheck)
        self.layout.addWidget(self.csvOptions);self.referenceNotice=self.label('reference_only');self.layout.addWidget(self.referenceNotice)
        self.tabs=QTabWidget();self.previewContainer=QWidget();self.previewLayout=QVBoxLayout(self.previewContainer)
        from .models import PreviewTableModel
        from .widgets import configure_table
        self.previewOffset=0;self.previewColumnOffset=0;self.lastPage=None
        controls=QHBoxLayout();self.previousButton=self.button('previous',lambda:self.page_step(-1));self.nextPageButton=self.button('next',lambda:self.page_step(1))
        controls.addWidget(self.previousButton);controls.addWidget(self.nextPageButton)
        self.pageSize=QSpinBox();self.pageSize.setRange(10,200);self.pageSize.setValue(100);controls.addWidget(self.label('page_size'));controls.addWidget(self.pageSize)
        self.sortColumn=QComboBox();self.sortColumn.addItem('—',None);controls.addWidget(self.label('sort'));controls.addWidget(self.sortColumn)
        self.sortDirection=self.combo([('ascending','ascending'),('descending','descending')]);controls.addWidget(self.sortDirection)
        controls.addWidget(self.button('apply',lambda:self.load_page(0)));self.previewLayout.addLayout(controls)
        filter_row=QHBoxLayout();self.filterColumn=QComboBox();self.filterValue=QLineEdit();filter_row.addWidget(self.label('filter'));filter_row.addWidget(self.filterColumn);filter_row.addWidget(self.filterValue)
        filter_row.addWidget(self.button('apply',lambda:self.load_page(0)));filter_row.addWidget(self.button('previous',lambda:self.column_step(-1)));filter_row.addWidget(self.button('next',lambda:self.column_step(1)))
        self.previewLayout.addLayout(filter_row)
        self.previewTable=QTableView();configure_table(self.previewTable);self.previewModel=PreviewTableModel();self.previewModel.setParent(self.previewTable);self.previewTable.setModel(self.previewModel)
        self.previewLayout.addWidget(self.previewTable,1);self.pageLabel=QLabel('—');self.previewLayout.addWidget(self.pageLabel)
        self.tabs.addTab(self.previewContainer,self.prefs.text('source'))
        self.profileText=QPlainTextEdit();self.profileText.setReadOnly(True);self.profileText.setMaximumBlockCount(10000)
        from .profile_view import ProfileView
        self.profileView=ProfileView(self.prefs);self.tabs.addTab(self.profileView,self.prefs.text('profile'));self.tabs.addTab(self.profileText,'JSON');self.layout.addWidget(self.tabs,1)
        self.nextButton=self.button('nav.setup',lambda:window.navigate('setup'));self.layout.addWidget(self.nextButton);self.nextButton.setEnabled(False)
        from .excel_panel import ExcelPanel
        from .quality_panel import QualityPanel
        self.qualityPanel=QualityPanel(window);self.tabs.addTab(self.qualityPanel,self.prefs.text("quality"))
        self.excelPanel=ExcelPanel(window);self.tabs.addTab(self.excelPanel,self.prefs.text('excel'));self.tabs.currentChanged.connect(self.tab_changed)


    def tab_changed(self,*_):
        source=self.tabs.currentWidget()==self.previewContainer;self.csvOptions.setVisible(source);self.referenceNotice.setVisible(source)

    def clear_input(self):
        self.excelPanel.clear();self.qualityPanel.clear()
        self.sourceLabel.setText('—');self.connectionLabel.setText(self.prefs.text('no_input_selected'));self.profileText.clear();self.profileView.clear_input();self.previewModel.replace([],[])
        self.lastPage=None;self.previewOffset=0;self.previewColumnOffset=0;self.pageLabel.setText('—');self.filterValue.clear();self.sortColumn.clear();self.filterColumn.clear()
        self.copyCheck.setChecked(False);self.separator.setText(',');self.nulls.setText('NA,NULL,null');self.nextButton.setEnabled(False)

    def load_page(self,offset=None):
        if not self.window.dataset:return
        metadata=self.window.dataset
        request={'source_path':metadata['source_path'],'input_fingerprint':metadata['input_fingerprint'],
                 'parse_options':metadata['parse_options'],'offset':self.previewOffset if offset is None else max(0,offset),
                 'limit':self.pageSize.value(),'column_offset':self.previewColumnOffset,
                 'sort_column':self.sortColumn.currentData(),'sort_direction':self.sortDirection.currentData(),'filters':[]}
        if self.filterColumn.currentData() and self.filterValue.text():
            request['filters']=[{'op':'eq','column':self.filterColumn.currentData(),'value':self.filterValue.text()}]
        self.window.request_preview(request)

    def apply_page(self,page):
        self.lastPage=page;self.previewOffset=page['offset'];self.previewModel.apply_page(page)
        self.pageLabel.setText(f"{page['offset']+1 if page['rows'] else 0}–{page['offset']+len(page['rows'])} / {page['total_rows']} · columns {page['column_offset']+1}–{page['column_offset']+len(page['columns'])} / {page['total_columns']} · {page['display_policy']}")
        self.previousButton.setEnabled(page['offset']>0);self.nextPageButton.setEnabled(page['offset']+len(page['rows'])<page['total_rows'])

    def page_step(self,direction):
        if self.lastPage:self.load_page(max(0,self.previewOffset+direction*self.lastPage['limit']))

    def column_step(self,direction):
        if self.lastPage:
            target=self.previewColumnOffset+direction*128
            if 0<=target<self.lastPage['total_columns']:self.previewColumnOffset=target;self.load_page(self.previewOffset)

    def parse_options(self):return {'separator':self.separator.text() or ',', 'null_values':[v for v in self.nulls.text().split(',') if v!=''],'encoding':'utf8'}

    def open_dialog(self):
        path,_=QFileDialog.getOpenFileName(self,self.prefs.text('open_data'),self.window.settings.output_directory(),'Data (*.csv *.parquet *.xlsx);;All files (*)')
        if path:self.window.request_import(path,self.parse_options(),copy_source=self.copyCheck.isChecked())

    def reconnect(self):
        if not self.window.project:return self.window.show_error('no_project')
        source=self.window.project.source()
        if not source:return self.open_dialog()
        path,_=QFileDialog.getOpenFileName(self,self.prefs.text('reconnect'),'','Data (*.csv *.parquet *.xlsx);;All files (*)')
        if path:self.window.request_import(path,source['parse_options'],expected_fingerprint=source['input_fingerprint'])

    def show_input(self,metadata):
        self.nextButton.setEnabled(True);self.sourceLabel.setText(metadata['source_path']);self.connectionLabel.setText(self.prefs.text('connected'))
        self.profileText.setPlainText(json.dumps(metadata['profile'],ensure_ascii=False,indent=2));self.profileView.apply_metadata(metadata)
        self.sortColumn.clear();self.sortColumn.addItem('—',None);self.filterColumn.clear();self.filterColumn.addItem('—',None)
        for column in metadata['columns']:self.sortColumn.addItem(column,column);self.filterColumn.addItem(column,column)
        self.previewColumnOffset=0;self.load_page(0)
        self.separator.setText(metadata['parse_options']['separator']);self.nulls.setText(','.join(metadata['parse_options']['null_values']))

    def dragEnterEvent(self,event):
        if any(url.isLocalFile() and url.toLocalFile().lower().endswith(('.csv','.parquet','.xlsx','.xls','.xlsm')) for url in event.mimeData().urls()):event.acceptProposedAction()

    def dropEvent(self,event):
        paths=[url.toLocalFile() for url in event.mimeData().urls() if url.isLocalFile()]
        if paths:self.window.request_import(paths[0],self.parse_options(),copy_source=self.copyCheck.isChecked());event.acceptProposedAction()

    def retranslate(self):
        super().retranslate()
        if hasattr(self,'connectionLabel'):
            dataset=getattr(self.window,'dataset',None);self.connectionLabel.setText(self.prefs.text(dataset.get('source_status','connected') if dataset else 'no_input_selected'))
        if hasattr(self,'tabs'):
            self.tabs.setTabText(0,self.prefs.text('source'));self.tabs.setTabText(1,self.prefs.text('profile'));self.tabs.setTabText(3,self.prefs.text('quality'));self.tabs.setTabText(4,self.prefs.text('excel'))
