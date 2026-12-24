"""Guided semantic setup. Pydantic remains the source of contract validation."""

from PySide6.QtCore import Signal,QSignalBlocker
from PySide6.QtWidgets import QFormLayout,QLineEdit,QComboBox,QCheckBox,QHBoxLayout,QLabel,QScrollArea,QWidget,QVBoxLayout,QGroupBox,QFileDialog
from dataparadox.contracts import MetricSpec
from dataparadox.configuration import load_config,save_config
from .widgets import Page

KIND_FIELDS={('binomial_rate',True):['numerator','denominator'],('binomial_rate',False):['target','positive_label','negative_label'],
             ('arithmetic_mean',True):['value_sum','observation_count','sum_of_squares'],('arithmetic_mean',False):['value_column'],
             ('count_rate',True):['event_count','exposure_sum','exposure_unit','observation_period'],
             ('count_rate',False):['count_column','exposure','exposure_unit','observation_period']}
OPTIONAL_FIELDS=['entity_id','cluster_id','time_column','frequency_weight','sample_weight']
TEXT_FIELDS={'exposure_unit','observation_period','numeric_absolute_tolerance','numeric_relative_tolerance'}


class MetricEditor(Page):
    configurationChanged=Signal(dict,bool)
    def __init__(self,window):
        super().__init__(window);self.metadata=None;self.loading=False;self.fieldLabels={};self.fields={}
        scroll=QScrollArea();scroll.setWidgetResizable(True);body=QWidget();self.form=QFormLayout(body)
        self.metricId=QLineEdit('metric_1');self.form.addRow(self.label('metric_id'),self.metricId)
        self.kind=self.combo([('kind.'+k,k) for k in ('binomial_rate','arithmetic_mean','count_rate')]);self.form.addRow(self.label('kind'),self.kind)
        self.grain=self.combo([('grain.'+g,g) for g in ('individual','event','aggregated','longitudinal')]);self.form.addRow(self.label('grain'),self.grain)
        self.compare=QComboBox();self.form.addRow(self.label('comparison_column'),self.compare)
        self.levelA=QComboBox();self.levelA.setEditable(True);self.levelB=QComboBox();self.levelB.setEditable(True)
        self.form.addRow(self.label('level_a'),self.levelA);self.form.addRow(self.label('level_b'),self.levelB)
        self.unit=QLineEdit('proportion');self.form.addRow(self.label('unit'),self.unit)
        names=list(dict.fromkeys(f for values in KIND_FIELDS.values() for f in values))+OPTIONAL_FIELDS
        for name in names:
            widget=QLineEdit() if name in TEXT_FIELDS else QComboBox()
            if name in ('positive_label','negative_label'):widget.setEditable(True)
            widget.setAccessibleName(self.prefs.text(name));label=self.label(name);self.fieldLabels[name]=label;self.fields[name]=widget;self.form.addRow(label,widget)
        self.missing=self.combo([('defer_missing','defer'),('exclude_accounted','exclude_with_accounting')])
        self.missing.setCurrentIndex(1);self.form.addRow(self.label('missing_policy'),self.missing)
        self.absolute=QLineEdit('0.000000000001');self.relative=QLineEdit('0.000000000001')
        self.form.addRow(self.label('numeric_absolute_tolerance'),self.absolute);self.form.addRow(self.label('numeric_relative_tolerance'),self.relative)
        self.independence=QCheckBox(self.prefs.text('confirm_independence'));self.bindings.append((self.independence,'confirm_independence','setText'));self.form.addRow(self.independence)
        self.confirm=QCheckBox(self.prefs.text('confirm_semantics'));self.bindings.append((self.confirm,'confirm_semantics','setText'));self.form.addRow(self.confirm)
        self.note=QLabel(self.prefs.state('needs_confirmation'));self.note.setWordWrap(True);self.form.addRow(self.note)
        scroll.setWidget(body);self.layout.addWidget(scroll,1)
        actions=QHBoxLayout();self.validateButton=self.button('validate',self.validate_and_save,True);actions.addWidget(self.validateButton)
        actions.addWidget(self.button('import_config',self.import_dialog));actions.addWidget(self.button('export_config',self.export_dialog));self.layout.addLayout(actions)
        self.kind.currentIndexChanged.connect(self.update_fields);self.grain.currentIndexChanged.connect(self.update_fields)
        self.compare.currentTextChanged.connect(self.update_levels);self.fields['target'].currentTextChanged.connect(self.update_labels)
        for widget in [self.metricId,self.unit,self.levelA,self.levelB,self.missing,self.independence,self.absolute,self.relative,*self.fields.values()]:
            signal=widget.textChanged if isinstance(widget,QLineEdit) else widget.toggled if isinstance(widget,QCheckBox) else widget.currentTextChanged
            signal.connect(self.meaning_changed)
        self.update_fields()

    def meaning_changed(self,*_):
        if not self.loading:self.confirm.setChecked(False)

    def update_fields(self):
        active=KIND_FIELDS[(self.kind.currentData(),self.grain.currentData()=='aggregated')]+OPTIONAL_FIELDS
        for name,widget in self.fields.items():widget.setVisible(name in active);self.fieldLabels[name].setVisible(name in active)
        if not self.loading:self.confirm.setChecked(False)

    def clear_input(self):
        self.metadata=None;self.loading=True;self.metricId.setText('metric_1');self.kind.setCurrentIndex(0);self.grain.setCurrentIndex(0)
        self.compare.clear();self.compare.addItem('—',None);self.levelA.clear();self.levelB.clear();self.unit.setText('proportion')
        for name,widget in self.fields.items():
            if isinstance(widget,QLineEdit):widget.clear()
            elif name in ('positive_label','negative_label'):widget.clear();widget.setEditText('')
            else:widget.clear();widget.addItem('—',None)
        self.missing.setCurrentIndex(1);self.absolute.setText('0.000000000001');self.relative.setText('0.000000000001');self.independence.setChecked(False)
        self.loading=False;self.update_fields();self.confirm.setChecked(False);self.note.setText(self.prefs.state('needs_confirmation'))

    def set_dataset(self,metadata):
        self.metadata=metadata;self.loading=True
        for combo in [self.compare,*[w for name,w in self.fields.items() if isinstance(w,QComboBox) and name not in ('positive_label','negative_label')]]:
            value=combo.currentText();block=QSignalBlocker(combo);combo.clear();combo.addItem('—',None)
            for column in metadata['columns']:combo.addItem(column,column)
            i=combo.findData(value);combo.setCurrentIndex(max(0,i));del block
        self.loading=False
        definition,confirmed=self.window.project.configuration('metric') if self.window.project else (None,False)
        if definition:self.load_definition(definition,confirmed=confirmed)
        else:self.confirm.setChecked(False);self.update_levels();self.update_labels()

    def update_levels(self):
        if self.loading:return
        values=self.metadata['column_choices'].get(self.compare.currentData(),[]) if self.metadata else []
        for combo in (self.levelA,self.levelB):
            old=combo.currentText();block=QSignalBlocker(combo);combo.clear();combo.addItems(values)
            if old in values:combo.setCurrentText(old)
            del block
        if len(values)>1 and self.levelA.currentText()==self.levelB.currentText():self.levelB.setCurrentIndex(1)
        self.confirm.setChecked(False)

    def update_labels(self):
        if self.loading:return
        values=self.metadata['column_choices'].get(self.fields['target'].currentData(),[]) if self.metadata else []
        for name in ('positive_label','negative_label'):
            combo=self.fields[name];old=combo.currentText();combo.clear();combo.addItems(values);combo.setCurrentText(old)
        self.confirm.setChecked(False)

    @staticmethod
    def field_value(widget):
        if isinstance(widget,QLineEdit):return widget.text().strip() or None
        if widget.isEditable():return widget.currentData() if widget.currentIndex()>=0 and widget.currentText()==widget.itemText(widget.currentIndex()) else widget.currentText() or None
        return widget.currentData()

    def definition(self):
        kind,grain=self.kind.currentData(),self.grain.currentData()
        result={'metric_id':self.metricId.text().strip(),'kind':kind,'grain':grain,'comparison_column':self.compare.currentData(),
                'comparison_levels':[self.levelA.currentText(),self.levelB.currentText()],'unit':self.unit.text().strip(),
                'semantics_status':'confirmed' if self.confirm.isChecked() else 'proposed','missing_policy':self.missing.currentData(),
                'independence_confirmed':self.independence.isChecked(),'numeric_absolute_tolerance':self.absolute.text(),
                'numeric_relative_tolerance':self.relative.text()}
        for name in KIND_FIELDS[(kind,grain=='aggregated')]+OPTIONAL_FIELDS:result[name]=self.field_value(self.fields[name])
        return result

    def metric_spec(self,require_confirmation=True):
        if require_confirmation and not self.confirm.isChecked():raise ValueError('confirm_required')
        return MetricSpec.model_validate(self.definition())

    def load_definition(self,definition,*,confirmed=False):
        metric=MetricSpec.model_validate(definition);self.loading=True
        self.metricId.setText(metric.metric_id)
        self.kind.setCurrentIndex(self.kind.findData(metric.kind));self.grain.setCurrentIndex(self.grain.findData(metric.grain))
        self.compare.setCurrentIndex(max(0,self.compare.findData(metric.comparison_column)));self.unit.setText(metric.unit)
        self.loading=False;self.update_levels();self.loading=True
        for combo,value in ((self.levelA,metric.comparison_levels[0]),(self.levelB,metric.comparison_levels[1])):combo.setCurrentText(value)
        for name,widget in self.fields.items():
            value=getattr(metric,name)
            if isinstance(widget,QLineEdit):widget.setText(str(value) if value is not None else '')
            elif name in ('positive_label','negative_label'):
                widget.clear()
                if value is not None:widget.addItem(str(value),value)
            else:widget.setCurrentIndex(max(0,widget.findData(value)))
        self.missing.setCurrentIndex(self.missing.findData(metric.missing_policy));self.independence.setChecked(metric.independence_confirmed)
        self.absolute.setText(metric.numeric_absolute_tolerance);self.relative.setText(metric.numeric_relative_tolerance)
        self.loading=False;self.update_fields();self.confirm.setChecked(confirmed)

    def validate_and_save(self):
        try:
            metric=self.metric_spec();self.note.setText(self.prefs.text('configuration_valid')+' · '+self.prefs.state('not_validated'))
            if self.window.project:self.window.project.save_configuration('metric',metric.model_dump(),confirmed=True)
            self.configurationChanged.emit(metric.model_dump(),True)
        except Exception as exc:self.note.setText(self.prefs.text('confirm_required') if not self.confirm.isChecked() else self.prefs.text('error')+' · '+type(exc).__name__)

    def import_dialog(self):
        path,_=QFileDialog.getOpenFileName(self,self.prefs.text('import_config'),'','Configuration (*.json *.yaml *.yml)')
        if path:
            try:self.load_definition(load_config(path),confirmed=False)
            except Exception as exc:self.window.show_error(type(exc).__name__)

    def export_dialog(self):
        path,_=QFileDialog.getSaveFileName(self,self.prefs.text('export_config'),'metric.yaml','YAML (*.yaml);;JSON (*.json)')
        if path:
            try:save_config(path,self.metric_spec().model_dump())
            except Exception as exc:self.window.show_error(type(exc).__name__)
