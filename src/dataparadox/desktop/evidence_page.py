"""Phenomenon/evidence links, conditional support and contribution charts from core fields."""

import json
from PySide6.QtCore import Qt,QSignalBlocker,QTimer
from PySide6.QtWidgets import QHBoxLayout,QVBoxLayout,QSplitter,QTableView,QComboBox,QTabWidget,QWidget,QLabel,QToolButton,QGroupBox,QLineEdit,QSpinBox,QCheckBox,QMessageBox,QTreeWidget,QTreeWidgetItem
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
        top.addWidget(self.findingTable);self.linkTree=QTreeWidget();self.linkTree.setHeaderLabels(['ID','type / relation']);self.linkTree.currentItemChanged.connect(lambda item,previous:self.open_link(item));self.linkTree.itemActivated.connect(lambda item,column:self.open_link(item,navigate=True));top.addWidget(self.linkTree);top.setSizes([700,450]);self.technical=QToolButton();self.technical.setText(self.prefs.text('technical_evidence'));self.technical.setCheckable(True);top.setMaximumHeight(180);top.hide();self.technical.toggled.connect(top.setVisible);self.layout.addWidget(self.technical);self.layout.addWidget(top)
        self.findingTable.selectionModel().currentRowChanged.connect(lambda current,previous:self.select_finding(self.findingModel.source_row(current.row())))
        self.candidateChoice=QComboBox();self.candidateChoice.setMinimumWidth(0);self.candidateChoice.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon);self.candidateChoice.currentIndexChanged.connect(self.choose_candidate);self.layout.addWidget(self.candidateChoice)
        self.groupFilter=QLineEdit();self.groupPage=QSpinBox();self.groupPage.setMinimum(1)
        row=QHBoxLayout();row.addWidget(self.groupFilter,1);row.addWidget(self.groupPage);self.groupCount=QLabel();row.addWidget(self.groupCount);self.layout.addLayout(row)
        self.groupRow=row
        self.groupFilter.textChanged.connect(lambda:self.render_candidate());self.groupPage.valueChanged.connect(lambda:self.render_candidate())
        self.chartMode=self.combo([('rates','rates'),('difference','difference')]);self.layout.addWidget(self.chartMode);self.chartMode.currentIndexChanged.connect(self.render_candidate)
        self.tabs=QTabWidget();self.tables={};self.models={};self.visible_groups=[];self.selected_group_id=None
        for key in ('subgroups','contributions','frames'):
            widget=QWidget();layout=QVBoxLayout(widget);table=QTableView();configure_table(table);model=ReadOnlyTableModel();model.setParent(table);table.setModel(model);layout.addWidget(table)
            self.tables[key]=table;self.models[key]=model
            if key in ('subgroups','contributions'):
                chart=pg.PlotWidget();chart.setBackground('w');chart.setMinimumHeight(170);layout.insertWidget(0,chart);chart.setFixedHeight(260)
                if key=='subgroups':self.rateChart=chart
                else:self.contributionChart=chart
            self.tabs.addTab(widget,self.prefs.text(key))
        self.detailTree=JsonTree();self.detailTree.setHeaderLabels(['field','value']);self.tabs.addTab(self.detailTree,self.prefs.text('advanced'))
        self.layout.addWidget(self.tabs,2)
        self.tables['subgroups'].setMaximumHeight(200);self.tables['subgroups'].setSortingEnabled(True)
        self.tables['subgroups'].selectionModel().currentRowChanged.connect(lambda current,previous:self.select_group_row(current.row()))
        self.rateChart.scene().sigMouseClicked.connect(self.chart_clicked)
        self.compositionSummary=QLabel();self.compositionSummary.setWordWrap(True);self.tabs.widget(1).layout().insertWidget(0,self.compositionSummary)
        self.retranslate()
        for widget in (self.sensitive,self.notice,self.technical,self.candidateChoice,self.chartMode):self.layout.removeWidget(widget)
        self.layout.removeItem(self.groupRow)
        for widget in (self.groupFilter,self.groupPage,self.groupCount):self.groupRow.removeWidget(widget)
        row=QHBoxLayout();row.addWidget(self.sensitive);row.addWidget(self.notice,1);self.layout.insertLayout(1,row)
        row=QHBoxLayout();row.addWidget(self.candidateChoice,1);row.addWidget(self.technical);self.layout.insertLayout(2,row)
        row=QHBoxLayout();row.addWidget(self.groupFilter,1);row.addWidget(self.groupPage);row.addWidget(self.groupCount);row.addWidget(self.chartMode);self.chartMode.setMaximumWidth(200);self.layout.insertLayout(3,row)

    def sensitive_changed(self,checked):
        if checked and not self.sensitivity_confirmed:
            answer=QMessageBox.warning(self,self.prefs.text('show_sensitive'),self.prefs.text('sensitive_notice'),QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No)
            if answer!=QMessageBox.StandardButton.Yes:self.sensitive.setChecked(False);return
            self.sensitivity_confirmed=True
        if not checked:
            block=QSignalBlocker(self.groupFilter);self.groupFilter.clear();del block
        self.render_candidate()

    def set_presenter(self,presenter):
        self.presenter=presenter;self.selected_evidence_id=None;self.findingModel.replace(['phenomenon_id','subtype','evidence count','validation_status'],
            [[f['phenomenon_id'],self.prefs.state(f['subtype']),len(f['evidence_ids']),self.prefs.state(f.get('validation_status','not_validated'))] for f in presenter.findings()])
        self.linkTree.clear();self.detailTree.clear()
        if presenter.findings():self.findingTable.selectRow(0);self.select_finding(0)
        else:self.fill_candidates(presenter.candidates());self.show_specialized()

    def fill_candidates(self,candidates):
        old=self.candidateChoice.currentData();block=QSignalBlocker(self.candidateChoice);self.candidateChoice.clear()
        for candidate in candidates:self.candidateChoice.addItem(self.prefs.state(candidate['transform_family'])+' · '+', '.join(candidate.get('split_columns',[])),candidate['candidate_id'])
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
            chart.clear();chart.setToolTip('');chart.setAccessibleDescription('');chart.setLabel('left','');chart.getAxis('bottom').setTicks([]);chart.setRange(xRange=(0,1),yRange=(0,1),padding=0);chart.enableAutoRange()

    def render_candidate(self):
        old_group=getattr(self,'selected_group_id',None)
        self.clear_charts();self.rateChart.setToolTip('');self.rateChart.setAccessibleDescription('');self.groupHighlight=None
        for model in self.models.values():model.replace([],[])
        if not self.presenter:return
        identifier=self.candidateChoice.currentData();candidate=next((c for c in self.presenter.candidates() if c['candidate_id']==identifier),None)
        self.current_candidate=candidate
        if not candidate:self.show_specialized();return
        result=candidate.get('result',{});groups=result.get('subgroup_effects',[])
        frame_rows=[['registered_baseline',candidate.get('registered_baseline_population_fingerprint'),self.prefs.state(candidate.get('registered_baseline_claim_status'))],
                    ['candidate_reference',candidate.get('candidate_reference_population_fingerprint'),self.prefs.state(candidate.get('candidate_reference_claim_status'))],
                    ['transformed',candidate.get('transformed_population_fingerprint'),self.prefs.state(candidate.get('baseline_frame_comparability'))]]
        baseline_fp=candidate.get('registered_baseline_population_fingerprint')
        frame_labels=('registered_baseline','candidate_reference','transformed')
        self.models['frames'].replace([self.prefs.text('frame'),self.prefs.text('population'),self.prefs.text('status')],
            [[self.prefs.text(name),self.prefs.text('same_population' if row[1] and baseline_fp and row[1]==baseline_fp else 'changed_population' if row[1] and baseline_fp else 'unknown_population'),row[2]] for name,row in zip(frame_labels,frame_rows)])
        selected=self.presenter.selected
        safe=evidence_view({'candidates':selected.get('candidates',[]),'baseline_metrics':selected.get('baseline_metrics'),'witnesses':selected.get('witnesses',[])})['status']=='displayable_local_aggregates'
        allowed=safe or self.sensitive.isChecked()
        self.notice.setText(self.prefs.text('local_private')+' · '+(self.prefs.state(candidate['terminal_status']) if allowed else self.prefs.text('sensitive_notice')))
        self.visible_groups=[];self.selected_group_id=None;self.compositionSummary.clear()
        if groups and allowed:
            indexed=[(i,g) for i,g in enumerate(groups) if not self.groupFilter.text() or self.groupFilter.text().casefold() in (str(g['stratum_key']) if self.sensitive.isChecked() else str(i+1)).casefold()]
            page_count=max(1,(len(indexed)+31)//32)
            block=QSignalBlocker(self.groupPage);self.groupPage.setMaximum(page_count);del block
            start=(self.groupPage.value()-1)*32;indexed=indexed[start:start+32]
            self.groupCount.setText(str(len(indexed))+' / '+str(len(groups)))
            labels=[str(g['stratum_key']) if self.sensitive.isChecked() else ('Group ' if self.prefs.language=='en' else '집단 ')+str(i+1) for i,g in indexed]
            self.visible_groups=[(identifier,str(g['stratum_key'])) for _,g in indexed]
            rows=[[label,g['A']['value'],g['B']['value'],g['A']['support'],g['B']['support'],g['effect_delta'],exact_text(g['effect_exact'])] for label,(_,g) in zip(labels,indexed)]
            self.chart_rows=rows
            from .facts import numeric
            facts=self.presenter.facts();ratio=facts.metric_kind=='binomial_rate';scale=100 if ratio else 1;unit='%' if ratio else facts.a.unit
            table_rows=[]
            for row,(_,g) in zip(rows,indexed):
                a=numeric(g['A'].get('value_exact'),unit,'',scale=scale)
                b=numeric(g['B'].get('value_exact'),unit,'',scale=scale)
                effect=numeric(g.get('effect_exact'),facts.effect.unit,'',scale=scale)
                table_rows.append([row[0],a.text(),b.text(),row[3],row[4],effect.text(signed=True),row[6]])
            self.models['subgroups'].replace([self.prefs.text('stratum'),'A','B',self.prefs.text('denominator' if ratio else 'support')+' A',self.prefs.text('denominator' if ratio else 'support')+' B',self.prefs.text('difference'),self.prefs.text('exact')],table_rows)
            baseline=selected.get('baseline_metrics') or {};points=[baseline]+[g for _,g in indexed]
            names=[self.prefs.text('overall')]+labels;xs=list(range(len(points)))
            self.rateChart.addLegend()
            difference=self.chartMode.currentData()=='difference'
            if difference:
                self.rateChart.addItem(pg.BarGraphItem(x=xs,height=[float('nan') if g.get('effect_delta') is None else g['effect_delta']*scale for g in points],width=.55,brush='#6846b5',name=self.prefs.text('difference')))
                self.rateChart.addItem(pg.InfiniteLine(pos=0,angle=0,pen=pg.mkPen('#67758b')))
                if facts.threshold.exact is not None:
                    direction=-1 if self.presenter.artifact.get('claim_spec',{}).get('relation')=='A_gt_B' else 1
                    self.rateChart.addItem(pg.InfiniteLine(pos=float(facts.threshold.exact)*scale*direction,angle=0,pen=pg.mkPen('#b06d20',style=Qt.PenStyle.DashLine),label=self.prefs.text('minimum_effect')))
            else:
                for key,offset,color in (('A',-.18,'#6846b5'),('B',.18,'#237c88')):
                    self.rateChart.addItem(pg.BarGraphItem(x=[x+offset for x in xs],height=[float('nan') if g.get(key,{}).get('value') is None else g[key]['value']*scale for g in points],width=.32,brush=color,name=key))
                if ratio:self.rateChart.setYRange(0,100,padding=.02)
            self.rateChart.getAxis('bottom').setTicks([list(zip(xs,names))]);self.rateChart.getAxis('left').enableAutoSIPrefix(False)
            self.rateChart.setLabel('left',facts.effect.unit if difference else unit)
            self.rateChart.setAccessibleName(self.prefs.text('subgroups'))
            self.rateChart.setToolTip(self.prefs.text('select_chart'))
            self.rateChart.setXRange(-.6,max(.6,len(points)-.4),padding=0)
            contributions=[[label,g['share_A'],g['share_B'],g['within_contribution'],g['composition_contribution']] for label,(_,g) in zip(labels,indexed)]
            self.models['contributions'].replace([self.prefs.text('stratum'),self.prefs.text('share')+' A',self.prefs.text('share')+' B',self.prefs.text('within'),self.prefs.text('composition')],
                [[row[0],format(row[1]*100,'.2f')+' %',format(row[2]*100,'.2f')+' %',format(row[3]*scale,'.2f')+' '+facts.effect.unit,format(row[4]*scale,'.2f')+' '+facts.effect.unit] for row in contributions])
            from .facts import contribution_facts
            components=contribution_facts(candidate,facts.effect.unit,scale)
            if components:
                within,composition,gap=components
                self.compositionSummary.setText(self.prefs.text('within')+' '+within.text(signed=True)+' + '+self.prefs.text('composition')+' '+composition.text(signed=True)+' = '+gap.text(signed=True)+' · '+self.prefs.text('arithmetic_not_causal'))
                for i,(value,color) in enumerate(zip(components,('#237c88','#a46f2d','#6846b5'))):
                    self.contributionChart.addItem(pg.BarGraphItem(x=[i],height=[float(value.exact)*scale],width=.6,brush=color))
                self.contributionChart.getAxis('bottom').setTicks([list(enumerate([self.prefs.text('within'),self.prefs.text('composition'),self.prefs.text('overall')]))])
                self.contributionChart.getAxis('left').enableAutoSIPrefix(False);self.contributionChart.setLabel('left',facts.effect.unit)
                self.contributionChart.setToolTip(' + '.join(value.exact_text for value in components[:2])+' = '+gap.exact_text)
            else:self.compositionSummary.setText(self.prefs.text('no_verified_decomposition'))
        else:self.groupCount.setText('0 / '+str(len(groups)))
        self.detailTree.clear()
        if self.sensitive.isChecked():
            selected_evidence=next((e for e in self.presenter.evidence() if e['evidence_id']==self.selected_evidence_id and e['candidate_id']==identifier),None)
            details={'evidence':selected_evidence,'candidate':candidate} if selected_evidence else {'candidate':candidate}
            self.fill_tree(self.detailTree.invisibleRootItem(),details)
        else:QTreeWidgetItem(self.detailTree,[self.prefs.text('show_sensitive'),self.prefs.text('sensitive_notice')])
        if old_group in self.visible_groups:
            target=self.visible_groups.index(old_group);model=self.models['subgroups']
            for row in range(model.rowCount()):
                if model.source_row(row)==target:self.tables['subgroups'].selectRow(row);self.select_group_row(row);break

    def select_group_row(self,row):
        model=self.models['subgroups'];index=model.source_row(row)
        if not 0<=index<len(self.visible_groups):return
        self.selected_group_id=self.visible_groups[index]
        old=getattr(self,'groupHighlight',None)
        if old is not None:self.rateChart.removeItem(old)
        self.groupHighlight=pg.InfiniteLine(pos=index+1,angle=90,pen=pg.mkPen('#ad801c',width=2))
        self.rateChart.addItem(self.groupHighlight)
        values=self.chart_rows[index];self.rateChart.setToolTip(str(values[0])+' · A '+str(values[1])+' (n='+str(values[3])+') · B '+str(values[2])+' (n='+str(values[4])+') · '+str(values[6]))
        self.rateChart.setAccessibleDescription(self.rateChart.toolTip())

    def chart_clicked(self,event):
        if not self.visible_groups:return
        point=self.rateChart.plotItem.vb.mapSceneToView(event.scenePos());target=round(point.x())-1
        if not 0<=target<len(self.visible_groups):return
        model=self.models['subgroups']
        for row in range(model.rowCount()):
            if model.source_row(row)==target:self.tables['subgroups'].selectRow(row);break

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
        if hasattr(self,'groupFilter'):
            self.groupFilter.setPlaceholderText(self.prefs.text('search_groups'));self.technical.setText(self.prefs.text('technical_evidence'))
        if hasattr(self,'tabs'):
            for index,key in enumerate(('subgroups','contributions','frames','advanced')):self.tabs.setTabText(index,self.prefs.text(key))
        self.render_candidate()
