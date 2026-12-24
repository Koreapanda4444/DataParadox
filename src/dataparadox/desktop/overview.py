"""Independent summary areas for baseline, mathematics, Claim, validation and coverage."""

from PySide6.QtCore import QSignalBlocker
from PySide6.QtWidgets import QFrame,QVBoxLayout,QLabel,QGridLayout,QHBoxLayout,QComboBox,QTableView
from .widgets import Page,configure_table
from .models import ReadOnlyTableModel
from .presentation import display_number,exact_text


class SummaryCard(QFrame):
    def __init__(self):
        super().__init__();self.setObjectName('card');layout=QVBoxLayout(self)
        self.title=QLabel();self.title.setWordWrap(True);self.value=QLabel('—');self.value.setWordWrap(True);self.detail=QLabel();self.detail.setWordWrap(True)
        layout.addWidget(self.title);layout.addWidget(self.value);layout.addWidget(self.detail)
    def set_content(self,title,value,detail=''):
        self.title.setText(title);self.value.setText(value);self.detail.setText(detail);self.setAccessibleName(title+' · '+value)


class OverviewPage(Page):
    def __init__(self,window):
        super().__init__(window,'overview');self.presenter=None
        self.analysisChoice=QComboBox();self.layout.addWidget(self.analysisChoice);self.analysisChoice.currentIndexChanged.connect(self.choose_analysis)
        self.banner=QLabel(self.prefs.text('no_result'));self.banner.setWordWrap(True);self.layout.addWidget(self.banner)
        grid=QGridLayout();self.cards={key:SummaryCard() for key in ('baseline','math_status','claim_flip','validation','coverage','causality')}
        for index,card in enumerate(self.cards.values()):grid.addWidget(card,index//3,index%3)
        self.layout.addLayout(grid)
        self.counts=QTableView();configure_table(self.counts);self.countModel=ReadOnlyTableModel();self.countModel.setParent(self.counts);self.counts.setModel(self.countModel);self.layout.addWidget(self.counts,1)
        actions=QHBoxLayout()
        for key in ('evidence','alternatives','coverage','history'):actions.addWidget(self.button('nav.'+key,lambda checked=False,key=key:window.navigate(key)))
        self.layout.addLayout(actions)

    def set_presenter(self,presenter):
        self.presenter=presenter;block=QSignalBlocker(self.analysisChoice);self.analysisChoice.clear()
        for index,analysis in enumerate(presenter.analyses):self.analysisChoice.addItem(analysis.get('metric_spec',{}).get('metric_id',presenter.artifact.get('artifact_profile','audit')),index)
        self.analysisChoice.setVisible(presenter.is_scan);self.analysisChoice.setCurrentIndex(presenter.index);del block;self.render()

    def choose_analysis(self,index):
        if self.presenter and index>=0:self.presenter.select(index);self.window.refresh_result_views()

    def render(self):
        if not self.presenter:return
        summary=self.presenter.summary();p=self.prefs
        self.banner.setText(p.text('local_private')+' · '+summary['profile']+' · '+summary['metric_id']+' · '+p.state(self.presenter.artifact.get('status','')))
        self.cards['baseline'].set_content(p.text('baseline'),p.state(summary['claim_status']),
            f"{display_number(summary['baseline_effect'])} {summary['unit']} · {exact_text(summary['baseline_effect_exact'])}"+ (f" · m={summary['threshold']} · {summary['relation']}" if summary['threshold'] is not None else ''))
        self.cards['math_status'].set_content(p.text('math_status'),'\n'.join(p.state(state) for state in summary['math_statuses']))
        self.cards['claim_flip'].set_content(p.text('claim_flip'),p.state(summary['claim_flip_search_status']),p.text('witness_count')+': '+display_number(summary['counters']['witness_item_count']))
        self.cards['validation'].set_content(p.text('validation'),'\n'.join(p.state(state) for state in summary['validation_statuses']))
        manifest=summary['manifest'];self.cards['coverage'].set_content(p.text('coverage'),p.state(manifest.get('search_status','not_applicable')),
            'exhaustive_within_declared_space='+str(manifest.get('exhaustive_within_declared_space','—')))
        self.cards['causality'].set_content(p.text('causality'),p.state(summary['causal_status']))
        labels={'finding_object_count':'finding_count','finding_count':'finding_count','candidate_count':'candidate_count','executed_count':'executed_count','witness_item_count':'witness_count'}
        self.countModel.replace([p.text('definition'),p.text('value'),'field'],[[p.text(labels[key])+(' (candidate)' if key=='finding_count' else ''),value,key] for key,value in summary['counters'].items()])
        self.cards['baseline'].value.setToolTip(summary['claim_status']);self.cards['claim_flip'].value.setToolTip(summary['claim_flip_search_status'])

    def retranslate(self):super().retranslate();self.render()
