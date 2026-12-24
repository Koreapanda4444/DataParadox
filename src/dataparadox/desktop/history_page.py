"""Canonical run history and actual recalculation, with separate comparison status."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QTableView,QHBoxLayout,QLabel,QPlainTextEdit
from .widgets import Page,configure_table
from .models import ReadOnlyTableModel


class HistoryPage(Page):
    def __init__(self,window):
        super().__init__(window,'history');self.runs=[]
        self.notice=self.label('history_notice');self.layout.addWidget(self.notice)
        row=QHBoxLayout();self.openButton=self.button('open_run',self.open_selected);self.reproduceButton=self.button('reproduce',self.reproduce_selected)
        row.addWidget(self.button('refresh',self.refresh));row.addWidget(self.openButton);row.addWidget(self.reproduceButton);row.addStretch();self.layout.addLayout(row)
        self.table=QTableView();configure_table(self.table);self.model=ReadOnlyTableModel();self.model.setParent(self.table);self.table.setModel(self.model);self.table.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows);self.table.setSelectionMode(QTableView.SelectionMode.SingleSelection)
        self.table.doubleClicked.connect(lambda _:self.open_selected());self.table.selectionModel().currentRowChanged.connect(lambda *_:self.show_detail());self.layout.addWidget(self.table,2)
        self.detail=QPlainTextEdit();self.detail.setReadOnly(True);self.layout.addWidget(self.detail,1)
        self.result=QLabel();self.result.setWordWrap(True);self.layout.addWidget(self.result)
        self.refresh()

    def refresh(self):
        project=self.window.project;old=self.selected_id();self.runs=project.history(1000) if project else []
        fields=['id','mode','status','started_at','finished_at','reproduction_status']
        self.model.replace(fields,[[self.prefs.state(run.get(k)) if k in ('status','reproduction_status') else run.get(k) for k in fields] for run in self.runs])
        index=next((i for i,r in enumerate(self.runs) if r['id']==old),0)
        if self.runs:self.table.selectRow(index)
        else:self.detail.clear()
        self.openButton.setEnabled(bool(self.runs));self.reproduceButton.setEnabled(bool(self.runs))

    def selected_id(self):
        if not hasattr(self,'table'):return None
        index=self.table.currentIndex().row()
        return self.runs[index]['id'] if 0<=index<len(self.runs) else None

    def show_detail(self):
        identifier=self.selected_id();project=self.window.project
        if not identifier or not project:return
        import json
        run=project.run(identifier);run['canonical_validation']='validated_on_commit_and_read' if run['artifact_path'] else 'not_available'
        run['exports']=project.exports(identifier);run['reproduction_performed']=run['reproduction_status'] in ('matched','differed')
        self.detail.setPlainText(json.dumps(run,ensure_ascii=False,indent=2));self.result.setText(self.prefs.state(run['reproduction_status']))

    def open_selected(self):
        identifier=self.selected_id()
        if identifier and not self.window.jobs.busy:self.window.jobs.start('artifact_read',{'project_path':str(self.window.project.path),'run_id':identifier})

    def reproduce_selected(self):
        identifier=self.selected_id()
        if not identifier or self.window.jobs.busy:return
        source=self.window.project.source()
        reference={k:source[k] for k in ('source_path','input_fingerprint','parse_options')} if source else None
        self.window.jobs.start('reproduce',{'project_path':str(self.window.project.path),'run_id':identifier,'source':reference})

    def retranslate(self):super().retranslate();self.refresh()
