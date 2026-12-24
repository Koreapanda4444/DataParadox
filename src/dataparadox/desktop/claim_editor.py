"""Explicit ClaimSpec direction, decimal threshold and authorized finite space."""

from PySide6.QtCore import Qt,QRegularExpression
from PySide6.QtGui import QRegularExpressionValidator
from PySide6.QtWidgets import QFormLayout,QLineEdit,QListWidget,QListWidgetItem,QCheckBox,QHBoxLayout,QLabel,QFileDialog,QSplitter
from dataparadox.contracts import ClaimSpec
from dataparadox.configuration import load_config,save_config
from .filters import FilterEditor
from .widgets import Page


class ClaimEditor(Page):
    def __init__(self,window,metric_editor):
        super().__init__(window);self.metricEditor=metric_editor;self.metadata=None
        form=QFormLayout();self.claimId=QLineEdit('claim_1');form.addRow(self.label('claim_id'),self.claimId)
        self.relation=self.combo([('relation','A_gt_B'),('relation','A_lt_B')]);self.relation.setItemText(0,'A > B + m');self.relation.setItemText(1,'A < B − m');form.addRow(self.label('relation'),self.relation)
        self.threshold=QLineEdit('0');self.threshold.setValidator(QRegularExpressionValidator(QRegularExpression(r'\d*(?:\.\d*)?')));form.addRow(self.label('minimum_effect'),self.threshold)
        self.profile=self.combo([('search_profile','auto_default'),('search_profile','exhaustive_small')]);self.profile.setItemText(0,'auto_default');self.profile.setItemText(1,'exhaustive_small');self.profile.setCurrentIndex(1);form.addRow(self.label('search_profile'),self.profile)
        self.missing=self.combo([('state.deferred','defer'),('state.changed','complete_case_with_accounting')]);form.addRow(self.label('missing_split_policy'),self.missing)
        self.holdout=self.combo([('exploratory_only','exploratory_only'),('registered_holdout','registered_holdout')]);form.addRow(self.label('holdout_protocol_mode'),self.holdout)
        self.layout.addLayout(form);self.layout.addWidget(self.label('transformations'))
        controls=QHBoxLayout();self.stratify=QCheckBox(self.prefs.text('stratify'));self.stratify.setChecked(True)
        self.exclude=QCheckBox(self.prefs.text('exclude_whole_stratum'))
        self.bindings.extend([(self.stratify,'stratify','setText'),(self.exclude,'exclude_whole_stratum','setText')]);controls.addWidget(self.stratify);controls.addWidget(self.exclude);self.layout.addLayout(controls)
        self.layout.addWidget(self.label('splits'));self.splits=QListWidget();self.splits.setMaximumHeight(140);self.layout.addWidget(self.splits)
        self.layout.addWidget(self.label('baseline_filters'));self.filters=FilterEditor(self.prefs);self.layout.addWidget(self.filters,1)
        self.note=QLabel(self.prefs.state('needs_confirmation'));self.note.setWordWrap(True);self.layout.addWidget(self.note)
        actions=QHBoxLayout();actions.addWidget(self.button('validate',self.validate_and_save,True));actions.addWidget(self.button('import_config',self.import_dialog));actions.addWidget(self.button('export_config',self.export_dialog));self.layout.addLayout(actions)

    def clear_input(self):
        self.metadata=None;self.claimId.setText('claim_1');self.threshold.setText('0');self.relation.setCurrentIndex(0);self.profile.setCurrentIndex(1);self.missing.setCurrentIndex(0);self.holdout.setCurrentIndex(0)
        self.stratify.setChecked(True);self.exclude.setChecked(False);self.splits.clear();self.filters.set_columns([]);self.filters.load_filters([]);self.note.setText(self.prefs.state('needs_confirmation'))

    def set_dataset(self,metadata):
        self.metadata=metadata;selected={self.splits.item(i).text() for i in range(self.splits.count()) if self.splits.item(i).checkState()==Qt.CheckState.Checked}
        self.splits.clear()
        for column in metadata['columns']:
            item=QListWidgetItem(column);item.setFlags(item.flags()|Qt.ItemFlag.ItemIsUserCheckable);item.setCheckState(Qt.CheckState.Checked if column in selected else Qt.CheckState.Unchecked);self.splits.addItem(item)
        self.filters.set_columns(metadata['columns'])
        definition,_=self.window.project.configuration('claim') if self.window.project else (None,False)
        if definition:self.load_definition(definition)

    def claim_spec(self,metric=None):
        metric=metric or self.metricEditor.metric_spec()
        transformations=[]
        if self.stratify.isChecked():transformations.append('stratify')
        if self.exclude.isChecked():transformations.append('exclude_whole_stratum')
        claim=ClaimSpec(claim_id=self.claimId.text().strip(),metric_id=metric.metric_id,comparison_levels=metric.comparison_levels,
                        relation=self.relation.currentData(),minimum_effect=self.threshold.text(),baseline_population_filters=self.filters.filters(),
                        allowed_transformations=transformations,allowed_split_columns=[self.splits.item(i).text() for i in range(self.splits.count()) if self.splits.item(i).checkState()==Qt.CheckState.Checked],
                        missing_split_policy=self.missing.currentData(),search_profile=self.profile.currentData(),holdout_validation=self.holdout.currentData())
        claim.check_metric(metric);return claim

    def load_definition(self,definition):
        claim=ClaimSpec.model_validate(definition);self.holdout.setCurrentIndex(self.holdout.findData(claim.holdout_validation));self.claimId.setText(claim.claim_id);self.threshold.setText(claim.minimum_effect)
        self.relation.setCurrentIndex(self.relation.findData(claim.relation));self.profile.setCurrentIndex(self.profile.findData(claim.search_profile));self.missing.setCurrentIndex(self.missing.findData(claim.missing_split_policy))
        self.stratify.setChecked('stratify' in claim.allowed_transformations);self.exclude.setChecked('exclude_whole_stratum' in claim.allowed_transformations)
        for i in range(self.splits.count()):self.splits.item(i).setCheckState(Qt.CheckState.Checked if self.splits.item(i).text() in claim.allowed_split_columns else Qt.CheckState.Unchecked)
        self.filters.load_filters(claim.model_dump()['baseline_population_filters'])

    def validate_and_save(self):
        try:
            metric=self.metricEditor.metric_spec();claim=self.claim_spec(metric)
            self.window.project.save_configuration('metric',metric.model_dump(),confirmed=True);self.window.project.save_configuration('claim',claim.model_dump(),confirmed=True)
            self.note.setText(self.prefs.text('configuration_valid'))
        except Exception as exc:self.note.setText(self.prefs.text('error')+' · '+type(exc).__name__)

    def import_dialog(self):
        path,_=QFileDialog.getOpenFileName(self,self.prefs.text('import_config'),'','Configuration (*.json *.yaml *.yml)')
        if path:
            try:self.load_definition(load_config(path))
            except Exception as exc:self.window.show_error(type(exc).__name__)

    def export_dialog(self):
        path,_=QFileDialog.getSaveFileName(self,self.prefs.text('export_config'),'claim.yaml','YAML (*.yaml);;JSON (*.json)')
        if path:
            try:save_config(path,self.claim_spec().model_dump())
            except Exception as exc:self.window.show_error(type(exc).__name__)

    def retranslate(self):
        super().retranslate()
        if hasattr(self,'relation'):
            self.relation.setItemText(0,'A > B + m');self.relation.setItemText(1,'A < B − m');self.profile.setItemText(0,'auto_default');self.profile.setItemText(1,'exhaustive_small')
