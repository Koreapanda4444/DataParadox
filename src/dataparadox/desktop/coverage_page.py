"""Independent coverage, inference, population and persistent holdout inspection."""

from PySide6.QtWidgets import QTabWidget,QWidget,QVBoxLayout,QTreeWidget,QTableView,QHBoxLayout,QLineEdit,QFileDialog,QLabel,QToolButton,QGridLayout
from .widgets import Page,configure_table
from .models import ReadOnlyTableModel
from .json_tree import JsonTree


class CoveragePage(Page):
    def __init__(self,window):
        super().__init__(window,'coverage');self.presenter=None
        self.status=self.label('no_result');self.layout.addWidget(self.status)
        self.tabs=QTabWidget();self.trees={}
        self.primary={};self.technicalButtons={}
        for key in ('coverage','validation','frames'):
            container=QWidget();section=QVBoxLayout(container);label=QLabel();label.setWordWrap(True);section.addWidget(label);self.primary[key]=label
            if key=='coverage':
                self.accountTable=QTableView();configure_table(self.accountTable);self.accountModel=ReadOnlyTableModel(parent=self.accountTable);self.accountTable.setModel(self.accountModel);section.addWidget(self.accountTable)
            if key=='frames':
                self.frameTable=QTableView();configure_table(self.frameTable);self.frameModel=ReadOnlyTableModel(parent=self.frameTable);self.frameTable.setModel(self.frameModel);section.addWidget(self.frameTable)
            toggle=QToolButton();toggle.setCheckable(True);toggle.setText(self.prefs.text('technical_evidence'));section.addWidget(toggle);self.technicalButtons[key]=toggle
            tree=JsonTree();tree.setHeaderLabels(['field','value']);self.trees[key]=tree;section.addWidget(tree);tree.hide();toggle.toggled.connect(tree.setVisible)
            self.tabs.addTab(container,self.prefs.text(key))
        holdout=QWidget();layout=QVBoxLayout(holdout);layout.addWidget(self.label('holdout_notice'))
        self.ledgerPath=QLineEdit();self.ledgerPath.setReadOnly(True);row=QHBoxLayout();row.addWidget(self.ledgerPath,1);row.addWidget(self.button('open_ledger',self.choose_ledger));layout.addLayout(row)
        self.ledgerId=QLineEdit();self.ledgerId.setPlaceholderText(self.prefs.text('expected_ledger'));layout.addWidget(self.ledgerId)
        row=QGridLayout()
        for index,(key,callback) in enumerate((('inspect_ledger',self.inspect_ledger),('new_ledger',self.new_ledger),('register_protocol',self.register_protocol),('holdout_confirm',self.confirm_holdout))):row.addWidget(self.button(key,callback),index//2,index%2)
        layout.addLayout(row)
        self.holdoutStatus=QLabel(self.prefs.state('not_validated'));self.holdoutStatus.setWordWrap(True);layout.addWidget(self.holdoutStatus)
        self.ledgerTable=QTableView();configure_table(self.ledgerTable);self.ledgerModel=ReadOnlyTableModel();self.ledgerModel.setParent(self.ledgerTable);self.ledgerTable.setModel(self.ledgerModel);layout.addWidget(self.ledgerTable)
        self.holdoutDetail=JsonTree();layout.addWidget(self.holdoutDetail);self.tabs.addTab(holdout,'Holdout');self.layout.addWidget(self.tabs,1)

    def set_presenter(self,presenter):self.presenter=presenter;self.render()

    def render(self):
        if not self.presenter:return
        from .evidence_page import EvidencePage
        p=self.presenter;selected=p.selected;manifest=selected.get('manifest',{})
        self.status.setText(self.prefs.state(manifest.get('claim_flip_search_status','not_applicable'))+' · '+self.prefs.state('not_established'))
        from .explanations import explain
        statements=explain(p,self.prefs.language)
        self.primary['coverage'].setText(' '.join(row.text for row in statements if row.key=='scope'))
        self.primary['validation'].setText(' · '.join(self.prefs.state(code) for code in p.summary()['validation_statuses'])+'\n'+self.prefs.text('holdout_notice'))
        self.primary['frames'].setText(self.prefs.text('frames_notice'))
        fields=('universe_size','candidate_count','executed_count','finding_count','no_finding_count','ineligible_count','deferred_count','budget_not_evaluated_count','execution_error_count','enumeration_complete','exhaustive_within_declared_space')
        self.accountModel.replace([self.prefs.text('definition'),self.prefs.text('value')],[[self.prefs.text(key),self.prefs.state(manifest.get(key)) if isinstance(manifest.get(key),bool) else manifest.get(key)] for key in fields])
        evidence=self.window.pages.get('evidence')
        if evidence:self.frameModel.replace(evidence.models['frames'].headers,evidence.models['frames'].rows)
        values={'coverage':(manifest|{'declared_space_definition':selected.get('candidate_universe_definition',p.artifact.get('candidate_universe_definition')),'scan_coverage_limits':p.artifact.get('coverage_limits')}) if manifest else {'status':'not_applicable','profile':p.artifact.get('artifact_profile')},
                'validation':{'causal_status':p.artifact.get('causal_status','not_established'),'validation_status':p.summary()['validation_statuses'],
                              'inference':selected.get('baseline_metrics',{}).get('uncertainty',{}),'findings':[{'phenomenon_id':f['phenomenon_id'],'validation_status':f.get('validation_status','not_validated')} for f in p.findings()],
                              'policy':p.artifact.get('resolved_config',{}).get('policy',p.artifact.get('scan_config',{}).get('policy',{}))},
                'frames':[{'candidate_id':c['candidate_id'],**{k:v for k,v in c.items() if k.endswith(('claim_status','population_fingerprint')) or k in ('transform_family','baseline_frame_comparability','terminal_status','reason_codes')}} for c in p.candidates()]}
        for key,value in values.items():
            tree=self.trees[key];tree.clear();EvidencePage.fill_tree(self,tree.invisibleRootItem(),value)

    def fill_tree(self,*args,**kwargs):
        from .evidence_page import EvidencePage
        return EvidencePage.fill_tree(self,*args,**kwargs)

    def choose_ledger(self):
        path,_=QFileDialog.getOpenFileName(self,self.prefs.text('open_ledger'),'', 'JSON (*.json)')
        if path:self.ledgerPath.setText(path)

    def inspect_ledger(self):
        if not self.window.jobs.busy:self.window.jobs.start('holdout',{'operation':'inspect','path':self.ledgerPath.text(),'expected_id':self.ledgerId.text()})

    def new_ledger(self):
        path,_=QFileDialog.getSaveFileName(self,self.prefs.text('new_ledger'),'', 'JSON (*.json)')
        if path and not self.window.jobs.busy:self.window.jobs.start('holdout',{'operation':'initialize','path':path})

    def register_protocol(self):
        if not self.presenter or not self.presenter.is_audit or self.window.jobs.busy:return
        path,_=QFileDialog.getOpenFileName(self,self.prefs.text('registered_protocol'),'', 'JSON/YAML (*.json *.yaml *.yml)')
        if path:self.window.jobs.start('holdout',{'operation':'register','path':self.ledgerPath.text(),'expected_id':self.ledgerId.text(),'protocol_path':path,'artifact':self.presenter.artifact})

    def confirm_holdout(self):
        if not self.presenter or not self.presenter.is_audit or self.window.jobs.busy:return
        protocol,_=QFileDialog.getOpenFileName(self,self.prefs.text('registered_protocol'),'', 'JSON/YAML (*.json *.yaml *.yml)')
        if not protocol:return
        data,_=QFileDialog.getOpenFileName(self,self.prefs.text('holdout_data'),'', 'Data (*.csv *.parquet)')
        if data:self.window.jobs.start('holdout',{'operation':'confirm','path':self.ledgerPath.text(),'expected_id':self.ledgerId.text(),'protocol_path':protocol,'data':data,'artifact':self.presenter.artifact})

    def accept_holdout(self,payload):
        if payload.get('ledger_id'):
            self.ledgerPath.setText(payload['path']);self.ledgerId.setText(payload['ledger_id'])
        self.holdoutStatus.setText(self.prefs.state(payload.get('validation_status','not_validated'))+' · '+self.prefs.state(payload.get('ledger_integrity_status','unverified'))+' · '+self.prefs.text('ledger_reason_details') if payload.get('reason_code') else self.prefs.state(payload.get('validation_status','not_validated'))+' · '+self.prefs.state(payload.get('ledger_integrity_status','unverified')))
        self.holdoutDetail.set_value({k:v for k,v in payload.items() if k!='records'})
        records=payload.get('records',[])
        fields=['record_sequence','event_type','usage_time','used_for_selection','viewed_result','supported','validation_attempt_index','linked_run_ids']
        self.ledgerModel.replace(fields,[[r.get(k) for k in fields] for r in records])

    def retranslate(self):
        super().retranslate()
        if hasattr(self,'technicalButtons'):
            for button in self.technicalButtons.values():button.setText(self.prefs.text('technical_evidence'))
            self.ledgerId.setPlaceholderText(self.prefs.text('expected_ledger'))
        if hasattr(self,'tabs'):
            for i,key in enumerate(('coverage','validation','frames')):self.tabs.setTabText(i,self.prefs.text(key))
        self.render()
