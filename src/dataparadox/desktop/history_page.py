"""Canonical run history and actual recalculation, with separate comparison status."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QTableView,QHBoxLayout,QLabel,QPlainTextEdit,QCheckBox,QSpinBox,QFormLayout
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
        self.exportProfile=self.combo([('local_private','local_full'),('share_redacted','share_redacted')]);self.layout.addWidget(self.exportProfile)
        self.contextConfirmed=QCheckBox(self.prefs.text('disclosure_review'));self.statusesConfirmed=QCheckBox(self.prefs.text('derived_review'))
        self.classification=self.combo([('unknown','unknown'),('synthetic','synthetic'),('reviewed_aggregate','reviewed_aggregate')]);self.minimumSupport=QSpinBox();self.minimumSupport.setRange(2,1000000);self.minimumSupport.setValue(30)
        for widget in (self.classification,self.contextConfirmed,self.statusesConfirmed,self.minimumSupport):self.layout.addWidget(widget)
        self.externalIndex=QCheckBox(self.prefs.text('external_index'));self.layout.addWidget(self.externalIndex)
        actions=QHBoxLayout();self.exportButton=self.button('export',self.export_dialog);actions.addWidget(self.exportButton);actions.addWidget(self.button('bundle_replay',self.replay_bundle));self.layout.addLayout(actions)
        self.exportProfile.currentIndexChanged.connect(self.update_export_options);self.update_export_options();self.refresh()

    def refresh(self,preferred_id=None):
        project=self.window.project;old=preferred_id or self.selected_id();self.runs=project.history(1000) if project else []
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

    def retranslate(self):
        super().retranslate();self.refresh()
        if hasattr(self,'contextConfirmed'):
            self.contextConfirmed.setText(self.prefs.text('disclosure_review'));self.statusesConfirmed.setText(self.prefs.text('derived_review'));self.externalIndex.setText(self.prefs.text('external_index'))

    def export_dialog(self):
        from pathlib import Path
        from PySide6.QtWidgets import QFileDialog,QMessageBox
        identifier=self.selected_id()
        if not identifier or self.window.jobs.busy:return
        if not self.window.artifact or self.window.displayed_run_id!=identifier:
            self.result.setText(self.prefs.text('open_before_export'));return
        profile=self.exportProfile.currentData();special=self.window.artifact.get('artifact_profile')
        if profile=='share_redacted' and special:return
        answer=QMessageBox.warning(self,self.prefs.text('export'),self.prefs.text('private_export_notice') if profile=='local_full' else self.prefs.text('share_export_notice'),QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No)
        if answer!=QMessageBox.StandardButton.Yes:return
        filters='JSON (*.json);;HTML (*.html);;Markdown (*.md)'+(';;ZIP (*.zip)' if not special else '')
        path,_=QFileDialog.getSaveFileName(self,self.prefs.text('export'),str(Path(self.window.settings.output_directory())/('result-'+identifier+'.json')),filters)
        if not path:return
        source=self.window.project.source();protected=[str(self.window.project.path),str(self.window.project.data_dir)]
        if source:protected.append(source['source_path'])
        policy={'explicit_export_request':True,'disclosure_context_confirmed':self.contextConfirmed.isChecked(),'data_classification':self.classification.currentData(),'allow_derived_statuses':self.statusesConfirmed.isChecked(),'minimum_group_support':self.minimumSupport.value()}
        self.window.jobs.start('export',{'project_path':str(self.window.project.path),'run_id':identifier,'path':path,'profile':profile,'share_policy':policy,'external_index':self.externalIndex.isChecked(),'protected_paths':protected})

    def replay_bundle(self):
        from PySide6.QtWidgets import QFileDialog
        if self.window.jobs.busy:return
        bundle,_=QFileDialog.getOpenFileName(self,self.prefs.text('bundle_replay'),'', 'ZIP (*.zip)')
        if not bundle:return
        data,_=QFileDialog.getOpenFileName(self,self.prefs.text('open_data'),'', 'Data (*.csv *.parquet)')
        if data:self.window.jobs.start('bundle_reproduce',{'bundle_path':bundle,'data':data})

    def update_export_options(self):
        special=bool(self.window.artifact and self.window.artifact.get('artifact_profile'))
        model=self.exportProfile.model();item=model.item(self.exportProfile.findData('share_redacted'));item.setEnabled(not special)
        if special:self.exportProfile.setCurrentIndex(0)
        share=self.exportProfile.currentData()=='share_redacted'
        for widget in (self.classification,self.contextConfirmed,self.statusesConfirmed,self.minimumSupport):widget.setVisible(share)
        self.externalIndex.setVisible(not special and not share)
