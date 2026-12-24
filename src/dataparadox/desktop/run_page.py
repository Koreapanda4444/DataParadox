"""Task control shows actual typed stages and candidate counts, not guessed percentages."""

from PySide6.QtWidgets import QHBoxLayout,QLabel,QProgressBar,QTableView,QFormLayout,QCheckBox,QSpinBox,QGroupBox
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
        self.seconds=QSpinBox();self.seconds.setRange(0,86400);self.seconds.setValue(int(window.settings.budget().get('time_budget_seconds',60) or 0))
        self.timeEnabled=QCheckBox();self.timeEnabled.setChecked(True);r=QHBoxLayout();r.addWidget(self.timeEnabled);r.addWidget(self.seconds);form.addRow(self.label('time_budget'),r)
        self.categories=QSpinBox();self.categories.setRange(2,10000);self.categories.setValue(8);form.addRow(self.label('category_limit'),self.categories)
        self.memory=QSpinBox();self.memory.setRange(1,1024*1024);self.memory.setValue(512);self.memoryEnabled=QCheckBox();r=QHBoxLayout();r.addWidget(self.memoryEnabled);r.addWidget(self.memory);form.addRow(self.label('memory_budget'),r)
        self.layout.addWidget(budget);self.layout.addWidget(self.label('preflight_notice'));self.mode.currentIndexChanged.connect(self.mode_changed);self.mode_changed()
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

    def policy(self):
        from dataparadox.contracts import ScanPolicy
        return ScanPolicy(max_candidates_executed=self.limit.value() if self.limitEnabled.isChecked() else None,
                          time_budget_seconds=self.seconds.value() if self.timeEnabled.isChecked() else None,
                          max_categories_per_split=self.categories.value(),memory_budget_bytes=self.memory.value()*1024*1024 if self.memoryEnabled.isChecked() else None)
