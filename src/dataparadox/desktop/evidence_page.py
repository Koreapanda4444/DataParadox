"""Phenomenon/evidence links, conditional support and contribution charts from core fields."""

import json
from PySide6.QtCore import Qt,QSignalBlocker,QTimer
from PySide6.QtWidgets import QHBoxLayout,QVBoxLayout,QSplitter,QTableView,QComboBox,QTabWidget,QWidget,QLabel,QCheckBox,QMessageBox,QTreeWidget,QTreeWidgetItem
import pyqtgraph as pg
from dataparadox.report import evidence_view
from .widgets import Page,configure_table
from .models import ReadOnlyTableModel
from .presentation import exact_text
from .json_tree import JsonTree


class EvidencePage(Page):
    def __init__(self,window):
        super().__init__(window,'evidence');self.presenter=None;self.current_candidate=None;self.selected_evidence_id=None;self.chart_rows=[];self.sensitivity_confirmed=False
        self.sensitive=QCheckBox(self.prefs.text('show_sensitive'));self.bindings.append((self.sensitive,'show_sensitive','setText'));self.sensitive.toggled.connect(self.sensitive_changed);self.layout.addWidget(self.sensitive)
        self.notice=self.label('local_private');self.layout.addWidget(self.notice)
        top=QSplitter();self.findingTable=QTableView();configure_table(self.findingTable);self.findingModel=ReadOnlyTableModel();self.findingModel.setParent(self.findingTable);self.findingTable.setModel(self.findingModel)
        top.addWidget(self.findingTable);self.linkTree=QTreeWidget();self.linkTree.setHeaderLabels(['ID','type / relation']);self.linkTree.currentItemChanged.connect(lambda item,previous:self.open_link(item));self.linkTree.itemActivated.connect(lambda item,column:self.open_link(item,navigate=True));top.addWidget(self.linkTree);top.setSizes([700,450]);self.layout.addWidget(top,1)
        self.findingTable.selectionModel().currentRowChanged.connect(lambda current,previous:self.select_finding(self.findingModel.source_row(current.row())))
        self.candidateChoice=QComboBox();self.candidateChoice.currentIndexChanged.connect(self.choose_candidate);self.layout.addWidget(self.candidateChoice)
        self.tabs=QTabWidget();self.tables={};self.models={}
        for key in ('subgroups','contributions','frames'):
            widget=QWidget();layout=QVBoxLayout(widget);table=QTableView();configure_table(table);model=ReadOnlyTableModel();model.setParent(table);table.setModel(model);layout.addWidget(table)
            self.tables[key]=table;self.models[key]=model
            if key in ('subgroups','contributions'):
                chart=pg.PlotWidget();chart.setBackground('w');chart.setMinimumHeight(170);layout.addWidget(chart)
                if key=='subgroups':self.rateChart=chart
                else:self.contributionChart=chart
            self.tabs.addTab(widget,self.prefs.text(key))
        self.detailTree=JsonTree();self.detailTree.setHeaderLabels(['field','value']);self.tabs.addTab(self.detailTree,self.prefs.text('advanced'))
        self.layout.addWidget(self.tabs,2)

    def sensitive_changed(self,checked):
        if checked and not self.sensitivity_confirmed:
            answer=QMessageBox.warning(self,self.prefs.text('show_sensitive'),self.prefs.text('sensitive_notice'),QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No)
            if answer!=QMessageBox.StandardButton.Yes:self.sensitive.setChecked(False);return
            self.sensitivity_confirmed=True
        self.render_candidate()

    def set_presenter(self,presenter):
        self.presenter=presenter;self.selected_evidence_id=None;self.findingModel.replace(['phenomenon_id','subtype','evidence count','validation_status'],
            [[f['phenomenon_id'],self.prefs.state(f['subtype']),len(f['evidence_ids']),self.prefs.state(f.get('validation_status','not_validated'))] for f in presenter.findings()])
        self.linkTree.clear();self.detailTree.clear()
        if presenter.findings():self.findingTable.selectRow(0);self.select_finding(0)
        else:self.fill_candidates(presenter.candidates());self.show_specialized()

    def fill_candidates(self,candidates):
        old=self.candidateChoice.currentData();block=QSignalBlocker(self.candidateChoice);self.candidateChoice.clear()
        for candidate in candidates:self.candidateChoice.addItem(candidate['transform_family']+' · '+candidate['candidate_id'],candidate['candidate_id'])
        index=self.candidateChoice.findData(old);self.candidateChoice.setCurrentIndex(max(0,index));del block;self.render_candidate()

    def select_finding(self,index):
        if not self.presenter or not 0<=index<len(self.presenter.findings()):return
        finding=self.presenter.findings()[index];self.selected_evidence_id=None;self.linkTree.clear()
        root=QTreeWidgetItem(self.linkTree,[finding['phenomenon_id'],'phenomenon']);root.setExpanded(True)
        for evidence in self.presenter.evidence():
            if evidence['evidence_id'] in finding['evidence_ids']:
                item=QTreeWidgetItem(root,[evidence['evidence_id'],evidence['detector_id']+' · '+self.prefs.state(evidence['subtype'])]);item.setData(0,Qt.ItemDataRole.UserRole,'evidence')
        for related in finding.get('related_phenomenon_ids',[]):
            item=QTreeWidgetItem(root,[related['phenomenon_id'],related['reason']]);item.setData(0,Qt.ItemDataRole.UserRole,'related')
        self.fill_candidates([c for c in self.presenter.candidates() if c['candidate_id'] in finding['candidate_ids']])

    def choose_candidate(self,*_):
        self.selected_evidence_id=None;self.render_candidate()

    def open_link(self,item,*,navigate=False):
        if item is None or not self.presenter:return
        role=item.data(0,Qt.ItemDataRole.UserRole);identifier=item.text(0)
        if role=='evidence':
            evidence=next((e for e in self.presenter.evidence() if e['evidence_id']==identifier),None)
            if not evidence:return
            index=self.candidateChoice.findData(evidence['candidate_id'])
            if index>=0:
                block=QSignalBlocker(self.candidateChoice);self.candidateChoice.setCurrentIndex(index);del block
            self.selected_evidence_id=identifier;self.render_candidate();self.tabs.setCurrentWidget(self.detailTree)
        elif role=='related':
            if navigate:
                index=next((i for i,f in enumerate(self.presenter.findings()) if f['phenomenon_id']==identifier),None)
                if index is not None:QTimer.singleShot(0,self,lambda:self.findingTable.selectRow(index));return
            self.detailTree.set_value({'related_phenomenon_id':identifier,'relation':item.text(1)});self.tabs.setCurrentWidget(self.detailTree)

    def clear_charts(self):
        self.chart_rows=[]
        for chart in (self.rateChart,self.contributionChart):
            chart.clear();chart.setLabel('left','');chart.getAxis('bottom').setTicks([]);chart.setRange(xRange=(0,1),yRange=(0,1),padding=0);chart.enableAutoRange()

    def render_candidate(self):
        self.clear_charts()
        for model in self.models.values():model.replace([],[])
        if not self.presenter:return
        identifier=self.candidateChoice.currentData();candidate=next((c for c in self.presenter.candidates() if c['candidate_id']==identifier),None)
        self.current_candidate=candidate
        if not candidate:self.show_specialized();return
        result=candidate.get('result',{});groups=result.get('subgroup_effects',[])
        frame_rows=[['registered_baseline',candidate.get('registered_baseline_population_fingerprint'),self.prefs.state(candidate.get('registered_baseline_claim_status'))],
                    ['candidate_reference',candidate.get('candidate_reference_population_fingerprint'),self.prefs.state(candidate.get('candidate_reference_claim_status'))],
                    ['transformed',candidate.get('transformed_population_fingerprint'),self.prefs.state(candidate.get('baseline_frame_comparability'))]]
        self.models['frames'].replace(['frame','fingerprint','status'],frame_rows)
        selected=self.presenter.selected
        safe=evidence_view({'candidates':selected.get('candidates',[]),'baseline_metrics':selected.get('baseline_metrics'),'witnesses':selected.get('witnesses',[])})['status']=='displayable_local_aggregates'
        allowed=safe or self.sensitive.isChecked()
        self.notice.setText(self.prefs.text('local_private')+' · '+(self.prefs.state(candidate['terminal_status']) if allowed else self.prefs.text('sensitive_notice')))
        if groups and allowed:
            labels=[g['stratum_key'] if self.sensitive.isChecked() else f'Stratum {index+1}' for index,g in enumerate(groups)]
            rows=[[label,g['A']['value'],g['B']['value'],g['A']['support'],g['B']['support'],g['effect_delta'],exact_text(g['effect_exact'])] for label,g in zip(labels,groups)]
            self.models['subgroups'].replace(['stratum','A','B','support A','support B','A−B','exact'],rows)
            contributions=[[label,g['share_A'],g['share_B'],g['within_contribution'],g['composition_contribution']] for label,g in zip(labels,groups)]
            self.models['contributions'].replace(['stratum','share A','share B','within','composition'],contributions)
            xs=list(range(len(groups)));self.chart_rows=rows
            self.rateChart.addLegend();self.rateChart.addItem(pg.BarGraphItem(x=[x-.18 for x in xs],height=[g['A']['value'] for g in groups],width=.32,brush='#7450ac',name='A'))
            self.rateChart.addItem(pg.BarGraphItem(x=[x+.18 for x in xs],height=[g['B']['value'] for g in groups],width=.32,brush='#218c96',name='B'))
            self.rateChart.getAxis('bottom').setTicks([list(zip(xs,labels))]);self.rateChart.setLabel('left',self.presenter.selected.get('metric_spec',{}).get('unit','value'))
            self.contributionChart.addItem(pg.BarGraphItem(x=[x-.18 for x in xs],height=[g['within_contribution'] for g in groups],width=.32,brush='#aa5d88'))
            self.contributionChart.addItem(pg.BarGraphItem(x=[x+.18 for x in xs],height=[g['composition_contribution'] for g in groups],width=.32,brush='#348a91'))
            self.contributionChart.getAxis('bottom').setTicks([list(zip(xs,labels))])
        self.detailTree.clear()
        if self.sensitive.isChecked():
            selected_evidence=next((e for e in self.presenter.evidence() if e['evidence_id']==self.selected_evidence_id and e['candidate_id']==identifier),None)
            details={'evidence':selected_evidence,'candidate':candidate} if selected_evidence else {'candidate':candidate}
            self.fill_tree(self.detailTree.invisibleRootItem(),details)
        else:QTreeWidgetItem(self.detailTree,[self.prefs.text('show_sensitive'),self.prefs.text('sensitive_notice')])

    def show_specialized(self):
        if not self.presenter:return
        artifact=self.presenter.artifact
        if artifact.get('artifact_profile') not in (None,'scan'):
            self.notice.setText(self.prefs.text('local_private')+' · '+artifact['artifact_profile']);self.detailTree.clear()
            if self.sensitive.isChecked():self.fill_tree(self.detailTree.invisibleRootItem(),artifact)
            else:QTreeWidgetItem(self.detailTree,[self.prefs.text('show_sensitive'),self.prefs.text('sensitive_notice')])
            self.tabs.setCurrentWidget(self.detailTree)

    def fill_tree(self,parent,value,*,depth=0,budget=None):
        tree=parent.treeWidget()
        if isinstance(tree,JsonTree):tree.set_value(value);return
        budget=budget if budget is not None else [1000]
        if budget[0]<=0 or depth>10:return
        items=value.items() if isinstance(value,dict) else enumerate(value) if isinstance(value,list) else []
        for key,child in items:
            if budget[0]<=0:QTreeWidgetItem(parent,['…','display limit']);break
            budget[0]-=1
            node=QTreeWidgetItem(parent,[str(key),'' if isinstance(child,(dict,list)) else str(child)])
            if isinstance(child,(dict,list)):self.fill_tree(node,child,depth=depth+1,budget=budget)
        if depth<2:parent.setExpanded(True)

    def retranslate(self):
        super().retranslate()
        if hasattr(self,'tabs'):
            for index,key in enumerate(('subgroups','contributions','frames','advanced')):self.tabs.setTabText(index,self.prefs.text(key))
        self.render_candidate()
