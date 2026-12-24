from PySide6.QtWidgets import QTabWidget
from .widgets import Page
from .metric_editor import MetricEditor


class SetupPage(Page):
    def __init__(self,window):
        super().__init__(window,'setup');self.tabs=QTabWidget();self.metricEditor=MetricEditor(window)
        self.tabs.addTab(self.metricEditor,self.prefs.text('metric'));self.layout.addWidget(self.tabs,1)
    def set_dataset(self,metadata):self.metricEditor.set_dataset(metadata)
    def retranslate(self):
        super().retranslate()
        if hasattr(self,'tabs'):self.tabs.setTabText(0,self.prefs.text('metric'))
