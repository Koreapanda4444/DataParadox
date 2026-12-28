"""Family-separated Witness, exact-threshold Near-Miss and existing Pareto projections."""

from PySide6.QtCore import QSignalBlocker
from PySide6.QtWidgets import QComboBox,QCheckBox,QLabel,QTableView,QTabWidget,QWidget,QVBoxLayout,QHBoxLayout,QMessageBox
import pyqtgraph as pg
from dataparadox.report import evidence_view
from .widgets import Page,configure_table
from .models import ReadOnlyTableModel
from .presentation import exact_text


class AlternativesPage(Page):
    def __init__(self,window):
        super().__init__(window,'alternatives');self.presenter=None;self.sensitivity_confirmed=False
        controls=QHBoxLayout();self.family=self.combo([('all_families','all'),('stratify','stratify'),('exclude_whole_stratum','exclude_whole_stratum')]);controls.addWidget(self.family)
        self.sensitive=QCheckBox(self.prefs.text('show_sensitive'));self.bindings.append((self.sensitive,'show_sensitive','setText'));controls.addWidget(self.sensitive);self.layout.addLayout(controls)
        self.status=QLabel(self.prefs.state('not_evaluated'));self.status.setWordWrap(True);self.layout.addWidget(self.status)
        self.emptyNotice=QLabel();self.emptyNotice.setWordWrap(True);self.layout.addWidget(self.emptyNotice)
        self.revise=self.button('review_threshold',lambda:window.navigate('setup'));self.layout.addWidget(self.revise)
        self.technical=QCheckBox(self.prefs.text('technical_evidence'));self.layout.addWidget(self.technical);self.technical.toggled.connect(self.show_identifiers)
        self.minimumModel=ReadOnlyTableModel();self.minimumTable=QTableView();configure_table(self.minimumTable);self.minimumModel.setParent(self.minimumTable);self.minimumTable.setModel(self.minimumModel);self.minimumTable.setMaximumHeight(110);self.layout.addWidget(self.minimumTable)
        self.tabs=QTabWidget();self.models={};self.tables={}
        for key in ('witnesses','near_miss','frontier'):
            table=QTableView();configure_table(table);model=ReadOnlyTableModel();model.setParent(table);table.setModel(model);self.models[key]=model;self.tables[key]=table;self.tabs.addTab(table,self.prefs.text(key))
        self.tabs.setMinimumHeight(180);self.tabs.setMaximumHeight(300);self.layout.addWidget(self.tabs,2);self.tabs.currentChanged.connect(self.update_empty_state)
        plots=QHBoxLayout();self.plots={}
        for family in ('stratify','exclude_whole_stratum'):
            plot=pg.PlotWidget();plot.setBackground('w');plot.setTitle(family);plot.setFixedHeight(180);self.plots[family]=plot;plots.addWidget(plot)
        self.layout.addLayout(plots,1)
        self.family.currentIndexChanged.connect(self.render);self.sensitive.toggled.connect(self.sensitive_changed)

    def sensitive_changed(self,checked):
        if checked and not self.sensitivity_confirmed:
            if QMessageBox.warning(self,self.prefs.text('show_sensitive'),self.prefs.text('sensitive_notice'),QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:
                self.sensitive.setChecked(False);return
            self.sensitivity_confirmed=True
        self.render()

    def set_presenter(self,presenter):self.presenter=presenter;self.render()

    def render(self):
        for model in self.models.values():model.replace([],[])
        for plot in self.plots.values():plot.clear();plot.setToolTip('');plot.setAccessibleDescription('');plot.setLabel('left','');plot.setLabel('bottom','');plot.getAxis('bottom').setTicks([]);plot.setRange(xRange=(0,1),yRange=(0,1),padding=0);plot.enableAutoRange()
        if not self.presenter:return
        artifact=self.presenter.artifact
        if not self.presenter.is_audit:
            self.status.setText(self.prefs.state('not_applicable_scan') if self.presenter.is_scan else str(artifact.get('frontier_status','not_evaluated')))
            self.minimumModel.replace([],[]);return
        family=self.family.currentData();mapping={c['candidate_id']:c for c in artifact['candidates']}
        self.status.setText(self.prefs.state(artifact['manifest']['claim_flip_search_status'])+'\n'+self.prefs.state(artifact['flip_frontier'].get('frontier_completeness','not_evaluated')))
        self.minimumModel.replace([self.prefs.text('family'),'minimality','space'],[[self.prefs.state(name),self.prefs.state(state),self.prefs.text(artifact['flip_frontier'].get('families',{}).get(name,{}).get('declared_space_name','space'))]
            for name,state in artifact['claim_flip_summary']['minimality_status_by_family'].items() if family=='all' or family==name])
        safe=evidence_view(artifact)['status']=='displayable_local_aggregates';allowed=safe or self.sensitive.isChecked()
        def include(item):return family=='all' or mapping[item['candidate_id']]['transform_family']==family
        def cost(w):
            value=w.get('witness_cost',{})
            return [value.get('unit'),value.get('value') if allowed else '—',exact_text(value.get('value_exact')) if allowed else '—']
        witnesses=[w for w in artifact['witnesses'] if include(w)]
        self.models['witnesses'].replace(['family','witness_id','candidate_id','target','cost unit','cost','exact cost','effect','exact effect','support A','support B','flip type'],
            [[mapping[w['candidate_id']]['transform_family'],w['witness_id'],w['candidate_id'],w.get('stratum_key',w.get('excluded_stratum_key')) if self.sensitive.isChecked() else 'private category',
              *cost(w),w['contrasted_effect_delta'] if allowed else '—',exact_text(w['contrasted_effect_exact']) if allowed else '—',w['support_A'] if allowed else '—',w['support_B'] if allowed else '—',w['flip_type']] for w in witnesses])
        near=[n for n in artifact['near_miss']['items'] if include(n)]
        self.models['near_miss'].replace(['family','candidate_id','target','distance','exact distance','threshold status','effect','support A','support B','scope'],
            [[mapping[n['candidate_id']]['transform_family'],n['candidate_id'],n['stratum_key'] if self.sensitive.isChecked() else 'private category',
              n['distance_to_opposite_threshold'] if allowed else '—',exact_text(n.get('distance_exact')) if allowed else '—',self.prefs.state(n['threshold_status']),n['effect_delta'] if allowed else '—',
              n['support_A'] if allowed else '—',n['support_B'] if allowed else '—',self.prefs.state(n['near_miss_best_scope'])] for n in near])
        points=[p for p in artifact['flip_frontier'].get('pareto_items',artifact['flip_frontier']['items']) if include(p)]
        self.models['frontier'].replace(['family','witness_id','candidate_id','cost unit','cost','exact cost','effect','support A','support B'],
            [[p['transform_family'],p['witness_id'],p['candidate_id'],*cost(p),p['contrasted_effect_delta'] if allowed else '—',p['support_A'] if allowed else '—',p['support_B'] if allowed else '—'] for p in points])
        for name,plot in self.plots.items():
            plot.setVisible(allowed and any(p['transform_family']==name for p in points) and (family=='all' or family==name));plot.setTitle(self.prefs.state(name))
            if allowed:
                values=[p for p in points if p['transform_family']==name]
                if values:
                    plot.setLabel('bottom',self.prefs.text(values[0]['witness_cost']['unit']));plot.setLabel('left',self.presenter.facts().effect.unit);plot.getAxis('left').enableAutoSIPrefix(False)
                    plot.addItem(pg.ScatterPlotItem(x=[p['witness_cost']['value'] for p in values],y=[p['contrasted_effect_delta']*self.presenter.facts().effect.scale for p in values],size=11,brush='#7450ac'))

        scale=self.presenter.facts().effect.scale;unit=self.presenter.facts().effect.unit
        def amount(value,row):return format(value*scale,'.2f')+' '+unit if isinstance(value,(int,float)) else str(value)
        def cost_amount(value,row):
            return (format(value*100,'.2f')+' %' if 'fraction' in str(row[4]) else str(value)) if isinstance(value,(int,float)) else str(value)
        for key,model in self.models.items():model.formatters={0:lambda value,row:self.prefs.state(value)}
        self.models['witnesses'].formatters[3]=lambda value,row:self.prefs.text(value) if value=='private category' else str(value)
        self.models['near_miss'].formatters[2]=lambda value,row:self.prefs.text(value) if value=='private category' else str(value)
        self.models['witnesses'].formatters.update({5:cost_amount,7:amount,4:lambda value,row:self.prefs.text(value)})
        self.models['near_miss'].formatters.update({3:amount,6:amount})
        self.models['frontier'].formatters.update({4:lambda value,row:self.prefs.text(value),6:amount})
        self.minimumTable.setColumnWidth(1,320)
        self.show_identifiers();self.update_empty_state()

    def show_identifiers(self,*_):
        show=self.technical.isChecked()
        for key,columns in (('witnesses',(1,2,6,8)),('near_miss',(1,4)),('frontier',(1,2,5))):
            for column in columns:self.tables[key].setColumnHidden(column,not show)

    def update_empty_state(self,*_):
        if not self.presenter:return
        key=('witnesses','near_miss','frontier')[self.tabs.currentIndex()]
        count=self.models[key].rowCount()
        self.emptyNotice.setText(self.prefs.text('items_count',count=count)+' · '+(self.prefs.text('strict_boundary_notice') if key=='near_miss' else self.prefs.text('empty_flip_notice') if count==0 else self.prefs.text('cost_family_notice')))
        self.revise.setVisible(count==0 or key=='near_miss')

    def retranslate(self):
        super().retranslate()
        if hasattr(self,'tabs'):
            for index,key in enumerate(('witnesses','near_miss','frontier')):self.tabs.setTabText(index,self.prefs.text(key))
        self.render()
