from PySide6.QtWidgets import QTabWidget
from .widgets import Page
from .metric_editor import MetricEditor


class SetupPage(Page):
    def __init__(self,window):
        super().__init__(window,'setup');self.tabs=QTabWidget();self.metricEditor=MetricEditor(window)
        self.tabs.addTab(self.metricEditor,self.prefs.text('metric'))
        from .claim_editor import ClaimEditor
        self.claimEditor=ClaimEditor(window,self.metricEditor);self.tabs.addTab(self.claimEditor,self.prefs.text('claim'))
        from .advanced_editor import AdvancedEditor
        self.advancedEditor=AdvancedEditor(window);self.tabs.addTab(self.advancedEditor,self.prefs.text('advanced'));self.layout.addWidget(self.tabs,1)
    def clear_input(self):
        self.metricEditor.clear_input();self.claimEditor.clear_input();self.advancedEditor.clear_input()

    def set_dataset(self,metadata):self.metricEditor.set_dataset(metadata);self.claimEditor.set_dataset(metadata);self.advancedEditor.set_dataset(metadata)
    def retranslate(self):
        super().retranslate()
        if hasattr(self,'tabs'):
            self.tabs.setTabText(0,self.prefs.text('metric'));self.tabs.setTabText(1,self.prefs.text('claim'));self.tabs.setTabText(2,self.prefs.text('advanced'))
