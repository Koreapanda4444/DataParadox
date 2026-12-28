"""Read-only quality findings with explicit sample/full scope and repair navigation."""
from PySide6.QtWidgets import QHBoxLayout,QLabel,QTableView,QCheckBox
from .widgets import Page,configure_table
from .models import ReadOnlyTableModel


class QualityPanel(Page):
    def __init__(self,window):
        super().__init__(window);self.result=None
        self.layout.addWidget(self.label('quality_notice'))
        row=QHBoxLayout();self.sample=self.button('quality_sample',lambda:self.request(False),True);self.full=self.button('quality_full',lambda:self.request(True));self.use_metric=QCheckBox(self.prefs.text('quality_metric'))
        self.bindings.append((self.use_metric,'quality_metric','setText'))
        for widget in (self.sample,self.full,self.use_metric):row.addWidget(widget)
        self.layout.addLayout(row);self.summary=QLabel();self.summary.setWordWrap(True);self.layout.addWidget(self.summary)
        self.table=QTableView();configure_table(self.table);self.model=ReadOnlyTableModel(parent=self.table);self.table.setModel(self.model);self.layout.addWidget(self.table)
        self.metricSummary=QLabel();self.metricSummary.setWordWrap(True);self.layout.addWidget(self.metricSummary)
        self.layout.addWidget(self.button('nav.setup',lambda:window.navigate('setup')))

    def clear(self):
        self.result=None;self.summary.clear();self.metricSummary.clear();self.model.replace([],[]);self.use_metric.setChecked(False)

    def set_busy(self,busy):
        ready=bool(self.window.dataset)
        self.sample.setEnabled(ready and not busy);self.full.setEnabled(ready and not busy)

    def request(self,full):
        if not self.window.dataset or self.window.jobs.busy:return
        data=self.window.dataset;metric=None
        if self.use_metric.isChecked():
            try:metric=self.window.pages['setup'].metricEditor.metric_spec(require_confirmation=False).model_dump()
            except Exception:return self.window.show_error('quality_metric_invalid')
        self.window.jobs.start('quality',{'source':{k:data[k] for k in ('source_path','input_fingerprint','parse_options')},'sample_limit':None if full else 10000,'metric':metric})

    def accept(self,result):
        if not self.window.dataset or result['input_fingerprint']!=self.window.dataset['input_fingerprint']:return
        self.result=result;self.retranslate()

    def retranslate(self):
        super().retranslate()
        if not self.result:return
        data=self.result
        self.summary.setText(self.prefs.text('quality_scope',scope=self.prefs.text('quality.'+data['scope']),checked=data['checked_rows'],total=data['total_rows'],groups=data['duplicate_group_count'],rows=data['duplicate_row_count']))
        keys=('column','missing','missing_ratio','empty_strings','outer_whitespace','unique_nonnull','constant','high_cardinality','numeric_conversion_failures','mixed_numeric_text','zero_numeric','negative_numeric')
        self.model.replace([self.prefs.text('quality.'+k) for k in keys],[[c[k] for k in keys] for c in data['columns']])
        metric=data['metric']
        if metric:
            reasons=metric['invalid_rows_by_reason']|metric['excluded_rows_by_reason']
            self.metricSummary.setText(self.prefs.text('quality_metric_summary',status=self.prefs.state(metric['calculation_status']),reasons=' · '.join(self.prefs.state(k)+': '+str(v) for k,v in reasons.items()) or '—',small=metric['small_group_warning'],imbalanced=metric['imbalanced_group_warning'])+'\n'+self.prefs.text('quality_inference'))
        else:self.metricSummary.setText(self.prefs.text('quality_no_metric'))
