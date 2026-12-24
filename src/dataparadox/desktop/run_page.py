"""Task control shows actual typed stages and candidate counts, not guessed percentages."""

from PySide6.QtWidgets import QHBoxLayout,QLabel,QProgressBar,QTableView,QFormLayout,QCheckBox,QSpinBox,QDoubleSpinBox,QGroupBox,QWidget,QLineEdit,QTableWidget,QTableWidgetItem,QFileDialog
from .widgets import Page,configure_table
from .models import ReadOnlyTableModel


class RunPage(Page):
    def __init__(self,window):
        super().__init__(window,'run');self.state=QLabel(self.prefs.text('ready'));self.layout.addWidget(self.state)
        from .advanced_editor import MODES
        self.mode=self.combo([('mode.'+m,m) for m in MODES]);self.layout.addWidget(self.mode)
        self.autoSafe=QCheckBox(self.prefs.text('auto_safe'));self.bindings.append((self.autoSafe,'auto_safe','setText'));self.layout.addWidget(self.autoSafe)
        budget=QGroupBox(self.prefs.text('budget'));form=QFormLayout(budget)
        self.limit=QSpinBox();self.limit.setRange(0,1_000_000);self.limit.setValue(int(window.settings.budget().get('max_candidates_executed',1000) or 0))
        self.limitEnabled=QCheckBox();self.limitEnabled.setChecked(True);r=QHBoxLayout();r.addWidget(self.limitEnabled);r.addWidget(self.limit);form.addRow(self.label('candidate_limit'),r)
        self.seconds=QDoubleSpinBox();self.seconds.setDecimals(6);self.seconds.setRange(0,86400);self.seconds.setValue(float(window.settings.budget().get('time_budget_seconds',60) or 0))
        self.timeEnabled=QCheckBox();self.timeEnabled.setChecked(True);r=QHBoxLayout();r.addWidget(self.timeEnabled);r.addWidget(self.seconds);form.addRow(self.label('time_budget'),r)
        self.categories=QSpinBox();self.categories.setRange(2,10000);self.categories.setValue(8);form.addRow(self.label('category_limit'),self.categories)
        self.memory=QSpinBox();self.memory.setRange(1,1024*1024);self.memory.setValue(512);self.memoryEnabled=QCheckBox();r=QHBoxLayout();r.addWidget(self.memoryEnabled);r.addWidget(self.memory);form.addRow(self.label('memory_budget'),r)
        self.layout.addWidget(budget);self.add_extended_policy();self.layout.addWidget(self.label('preflight_notice'));self.mode.currentIndexChanged.connect(self.mode_changed);self.mode_changed()
        self.bar=QProgressBar();self.bar.setRange(0,1);self.bar.setValue(0);self.layout.addWidget(self.bar)
        self.notice=self.label('progress_unknown');self.layout.addWidget(self.notice)
        actions=QHBoxLayout();self.startButton=self.button('start',lambda:window.start_analysis(),True)
        self.cancelButton=self.button('cancel',lambda:window.jobs.cancel());self.cancelButton.setEnabled(False)
        actions.addWidget(self.startButton);actions.addWidget(self.cancelButton);actions.addStretch();self.layout.addLayout(actions)
        self.events=[];self.eventModel=ReadOnlyTableModel(['#','phase','processed','total','status'])
        self.table=QTableView();configure_table(self.table);self.eventModel.setParent(self.table);self.table.setModel(self.eventModel);self.layout.addWidget(self.table,1)

    def on_busy(self,busy):
        self.startButton.setEnabled(not busy);self.cancelButton.setEnabled(busy)
        if busy:self.state.setText(self.prefs.state('running'));self.bar.setRange(0,0)

    def on_progress(self,event):
        self.state.setText(self.prefs.state(event.status)+' · '+self.prefs.text('phase.'+event.phase))
        if event.total_count is not None and event.total_count>0:
            self.bar.setRange(0,event.total_count);self.bar.setValue(event.processed_count or 0)
        elif event.event in ('started','progress'):self.bar.setRange(0,0)
        if event.event in ('result','failed','cancelled'):
            self.bar.setRange(0,1);self.bar.setValue(1 if event.status=='completed' else 0)
        self.events.append([event.sequence,self.prefs.text('phase.'+event.phase),event.processed_count,event.total_count,self.prefs.state(event.status)])
        self.events=self.events[-500:];self.eventModel.replace(self.eventModel.headers,self.events)

    def mode_changed(self):
        mode=self.mode.currentData();self.autoSafe.setVisible(mode=='scan')
        if hasattr(self.window.pages['setup'],'advancedEditor'):self.window.pages['setup'].advancedEditor.set_mode(mode)

    def add_extended_policy(self):
        from dataparadox.contracts import ScanPolicy
        defaults=ScanPolicy().model_dump();self.extraFields={}
        self.extraPanel=QWidget();form=QFormLayout(self.extraPanel)
        for key in ('max_candidates_generated','min_denominator_for_computation','subgroup_warning_denominator_below','top_k_per_family','random_seed','cache_max_bytes'):
            value=defaults[key];widget=QLineEdit('' if value is None else str(value));self.extraFields[key]=widget;form.addRow(self.label(key),widget)
        self.weightGrid=QTableWidget(0,2);self.weightGrid.setHorizontalHeaderLabels(['stratum key','reference weight']);self.weightGrid.setMinimumHeight(100);self.weightGrid.setMaximumHeight(180);form.addRow(self.label('reference_weights'),self.weightGrid)
        row=QHBoxLayout();row.addWidget(self.button('add_filter',lambda:self.weightGrid.insertRow(self.weightGrid.rowCount())));row.addWidget(self.button('remove',lambda:self.weightGrid.removeRow(self.weightGrid.currentRow())));form.addRow(row)
        actions=QHBoxLayout();actions.addWidget(self.button('import_config',self.import_policy));actions.addWidget(self.button('export_config',self.export_policy));form.addRow(actions)
        toggle=self.button('advanced_policy');toggle.setCheckable(True);toggle.toggled.connect(self.extraPanel.setVisible);self.layout.addWidget(toggle);self.layout.addWidget(self.extraPanel);self.extraPanel.hide()

    def policy(self):
        from dataparadox.contracts import ScanPolicy
        extra={key:int(widget.text()) if widget.text().strip() else None for key,widget in self.extraFields.items()}
        weights={}
        for row in range(self.weightGrid.rowCount()):
            key=self.weightGrid.item(row,0);value=self.weightGrid.item(row,1)
            if key is None or value is None or not key.text().strip() or key.text() in weights:raise ValueError('invalid_or_duplicate_reference_weight')
            weights[key.text()]=value.text()
        return ScanPolicy(max_candidates_executed=self.limit.value() if self.limitEnabled.isChecked() else None,
                          time_budget_seconds=self.seconds.value() if self.timeEnabled.isChecked() else None,
                          max_categories_per_split=self.categories.value(),memory_budget_bytes=self.memory.value()*1024*1024 if self.memoryEnabled.isChecked() else None,
                          standardization_reference_weights=weights or None,**extra)

    def load_policy(self,value):
        from dataparadox.contracts import ScanPolicy
        policy=ScanPolicy.model_validate(value)
        # Reject out-of-range native controls instead of silently clamping imported contracts.
        for widget,number in ((self.limit,policy.max_candidates_executed),(self.seconds,policy.time_budget_seconds),(self.categories,policy.max_categories_per_split)):
            if number is not None and (not widget.minimum()<=number<=widget.maximum() or (widget is not self.seconds and int(number)!=number) or (widget is self.seconds and round(number,widget.decimals())!=number)):raise ValueError('policy_value_outside_native_control_range')
        if policy.memory_budget_bytes is not None and policy.memory_budget_bytes%(1024*1024):raise ValueError('memory_budget_requires_whole_MiB')
        if policy.memory_budget_bytes is not None and not self.memory.minimum()<=policy.memory_budget_bytes//(1024*1024)<=self.memory.maximum():raise ValueError('memory_budget_outside_native_control_range')
        self.limitEnabled.setChecked(policy.max_candidates_executed is not None);self.limit.setValue(policy.max_candidates_executed or 0)
        self.timeEnabled.setChecked(policy.time_budget_seconds is not None);self.seconds.setValue(policy.time_budget_seconds or 0);self.categories.setValue(policy.max_categories_per_split)
        self.memoryEnabled.setChecked(policy.memory_budget_bytes is not None)
        if policy.memory_budget_bytes:self.memory.setValue(policy.memory_budget_bytes//(1024*1024))
        for key,widget in self.extraFields.items():
            number=getattr(policy,key);widget.setText('' if number is None else str(number))
        values=policy.standardization_reference_weights or {};self.weightGrid.setRowCount(len(values))
        for row,(key,weight) in enumerate(values.items()):self.weightGrid.setItem(row,0,QTableWidgetItem(key));self.weightGrid.setItem(row,1,QTableWidgetItem(weight))

    def import_policy(self):
        path,_=QFileDialog.getOpenFileName(self,self.prefs.text('import_config'),'', 'JSON/YAML (*.json *.yaml *.yml)')
        if path:
            try:
                from dataparadox.configuration import load_config
                self.load_policy(load_config(path))
            except Exception as exc:self.window.show_error(type(exc).__name__)

    def export_policy(self):
        path,_=QFileDialog.getSaveFileName(self,self.prefs.text('export_config'),'policy.yaml','YAML (*.yaml);;JSON (*.json)')
        if path:
            try:
                from dataparadox.configuration import save_config
                save_config(path,self.policy().model_dump())
            except Exception as exc:self.window.show_error(type(exc).__name__)
