"""Independent summary areas for baseline, mathematics, Claim, validation and coverage."""

from PySide6.QtCore import QSignalBlocker
from PySide6.QtWidgets import QFrame,QVBoxLayout,QLabel,QGridLayout,QHBoxLayout,QComboBox,QTableView,QGroupBox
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
        self.hero=QFrame();self.hero.setObjectName('card');hero=QVBoxLayout(self.hero)
        self.conclusion=QLabel();self.conclusion.setObjectName('sectionTitle');self.conclusion.setWordWrap(True);hero.addWidget(self.conclusion)
        self.effect=QLabel('—');self.effect.setObjectName('heroValue');hero.addWidget(self.effect)
        self.observed=QLabel();self.observed.setWordWrap(True);hero.addWidget(self.observed)
        self.threshold=QLabel();self.threshold.setWordWrap(True);hero.addWidget(self.threshold)
        self.layout.addWidget(self.hero)
        actions=QGridLayout()
        for index,key in enumerate(('evidence','alternatives','coverage','history')):
            actions.addWidget(self.button('nav.'+key,lambda checked=False,key=key:window.navigate(key),index==0),index//2,index%2)
        self.layout.addLayout(actions)
        self.explanation=QLabel();self.explanation.setWordWrap(True);self.explanation.setOpenExternalLinks(False)
        self.explanation.linkActivated.connect(self.open_explanation);self.layout.addWidget(self.explanation)
        self.grid=QGridLayout();self.cards={key:SummaryCard() for key in ('baseline','math_status','claim_flip','validation','coverage','causality')}
        for index,card in enumerate(self.cards.values()):self.grid.addWidget(card,index//3,index%3)
        self.layout.addLayout(self.grid)
        self.technical=QGroupBox(self.prefs.text('advanced'));self.technical.setCheckable(True);self.technical.setChecked(False)
        technical=QVBoxLayout(self.technical);self.counts=QTableView();configure_table(self.counts)
        self.countModel=ReadOnlyTableModel();self.countModel.setParent(self.counts);self.counts.setModel(self.countModel)
        self.counts.setMaximumHeight(230);technical.addWidget(self.counts);self.counts.hide();self.technical.toggled.connect(self.counts.setVisible)
        self.layout.addWidget(self.technical);self.layout.addStretch()

    def resizeEvent(self,event):
        super().resizeEvent(event)
        if not hasattr(self,'cards'):return
        columns=1 if self.width()<600 else 2 if self.width()<880 else 3
        if getattr(self,'_columns',None)==columns:return
        self._columns=columns
        for index,card in enumerate(self.cards.values()):self.grid.addWidget(card,index//columns,index%columns)

    def open_explanation(self,key):
        row=next((row for row in self.explanations if row.key==key),None)
        if not row:return
        self.window.navigate('evidence')
        if row.candidate_id:
            choice=self.window.pages['evidence'].candidateChoice;index=choice.findData(row.candidate_id)
            if index>=0:choice.setCurrentIndex(index)
            page=self.window.pages['evidence']
            if row.stratum_key is not None:
                target=next((i for i,key in enumerate(page.visible_groups) if key==(row.candidate_id,row.stratum_key)),None)
                if target is not None:
                    for i in range(page.models['subgroups'].rowCount()):
                        if page.models['subgroups'].source_row(i)==target:page.tables['subgroups'].selectRow(i);break

    def set_presenter(self,presenter):
        self.presenter=presenter;block=QSignalBlocker(self.analysisChoice);self.analysisChoice.clear()
        for index,analysis in enumerate(presenter.analyses):self.analysisChoice.addItem(analysis.get('metric_spec',{}).get('metric_id',presenter.artifact.get('artifact_profile','audit')),index)
        self.analysisChoice.setVisible(presenter.is_scan);self.analysisChoice.setCurrentIndex(presenter.index);del block;self.render()

    def choose_analysis(self,index):
        if self.presenter and index>=0:self.presenter.select(index);self.window.refresh_result_views()

    def render(self):
        if not self.presenter:return
        summary=self.presenter.summary();p=self.prefs;facts=self.presenter.facts()
        from .explanations import explain
        from html import escape
        self.explanations=explain(self.presenter,p.language)
        positive=facts.effect.exact is not None and facts.effect.exact>0
        self.conclusion.setText(('Overall A leads' if positive else 'Overall comparison') if p.language=='en' else ('전체에서는 A가 높습니다' if positive else '전체 비교 결과'))
        self.effect.setText(facts.effect.text(signed=True));self.effect.setToolTip(facts.effect.exact_text)
        self.observed.setText('A '+facts.a.text()+'     B '+facts.b.text())
        self.threshold.setText(p.text('minimum_effect')+' · '+facts.threshold.text()+'   |   '+p.state(summary['claim_status']))
        self.explanation.setText('<br><br>'.join(escape(row.text)+' <a href="'+row.key+'">'+('Evidence' if p.language=='en' else '근거')+'</a>' for row in self.explanations if row.key in ('reversal','near')))
        self.technical.setTitle(p.text('advanced'))
        self.banner.setText(p.text('local_private')+' · '+p.text(summary['profile'])+' · '+p.state(self.presenter.artifact.get('status','')))
        self.cards['baseline'].set_content(p.text('baseline'),p.state(summary['claim_status']),
            facts.effect.text(signed=True)+" · "+facts.effect.exact_text+ (f" · m={summary['threshold']} · {p.state(summary['relation'])}" if summary['threshold'] is not None else ''))
        self.cards['math_status'].set_content(p.text('math_status'),'\n'.join(p.state(state) for state in summary['math_statuses']))
        self.cards['claim_flip'].set_content(p.text('claim_flip'),p.state(summary['claim_flip_search_status']),p.text('witness_count')+': '+display_number(summary['counters']['witness_item_count']))
        self.cards['validation'].set_content(p.text('validation'),'\n'.join(p.state(state) for state in summary['validation_statuses']))
        manifest=summary['manifest'];self.cards['coverage'].set_content(p.text('coverage'),p.state(manifest.get('search_status','not_applicable')),
            p.text('exhaustive_within_declared_space')+' · '+p.state(manifest.get('exhaustive_within_declared_space')))
        self.cards['causality'].set_content(p.text('causality'),p.state(summary['causal_status']))
        labels={'finding_object_count':'finding_count','finding_count':'finding_candidate_count','candidate_count':'candidate_count','executed_count':'executed_count','witness_item_count':'witness_count'}
        self.countModel.replace([p.text('definition'),p.text('value')],[[p.text(labels[key]),value] for key,value in summary['counters'].items()])
        self.cards['baseline'].value.setToolTip(summary['claim_status']);self.cards['claim_flip'].value.setToolTip(summary['claim_flip_search_status'])

    def retranslate(self):super().retranslate();self.render()
