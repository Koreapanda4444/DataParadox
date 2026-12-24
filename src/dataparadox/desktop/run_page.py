"""Task control shows actual typed stages and candidate counts, not guessed percentages."""

from PySide6.QtWidgets import QHBoxLayout,QLabel,QProgressBar,QTableView
from .widgets import Page,configure_table
from .models import ReadOnlyTableModel


class RunPage(Page):
    def __init__(self,window):
        super().__init__(window,'run');self.state=QLabel(self.prefs.text('ready'));self.layout.addWidget(self.state)
        self.bar=QProgressBar();self.bar.setRange(0,1);self.bar.setValue(0);self.layout.addWidget(self.bar)
        self.notice=self.label('progress_unknown');self.layout.addWidget(self.notice)
        actions=QHBoxLayout();self.startButton=self.button('start',lambda:window.start_analysis(),True)
        self.cancelButton=self.button('cancel',lambda:window.jobs.cancel());self.cancelButton.setEnabled(False)
        actions.addWidget(self.startButton);actions.addWidget(self.cancelButton);actions.addStretch();self.layout.addLayout(actions)
        self.events=[];self.eventModel=ReadOnlyTableModel(['#','phase','processed','total','status'])
        self.table=QTableView();configure_table(self.table);self.table.setModel(self.eventModel);self.layout.addWidget(self.table,1)

    def on_busy(self,busy):
        self.startButton.setEnabled(not busy);self.cancelButton.setEnabled(busy)
        if busy:self.state.setText(self.prefs.state('running'));self.bar.setRange(0,0)

    def on_progress(self,event):
        self.state.setText(self.prefs.state(event.status)+' · '+event.phase)
        if event.total_count is not None and event.total_count>0:
            self.bar.setRange(0,event.total_count);self.bar.setValue(event.processed_count or 0)
        elif event.event in ('started','progress'):self.bar.setRange(0,0)
        if event.event in ('result','failed','cancelled'):
            self.bar.setRange(0,1);self.bar.setValue(1 if event.status=='completed' else 0)
        self.events.append([event.sequence,event.phase,event.processed_count,event.total_count,self.prefs.state(event.status)])
        self.events=self.events[-500:];self.eventModel.replace(self.eventModel.headers,self.events)
