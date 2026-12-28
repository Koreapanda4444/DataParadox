"""Reusable presentation widgets; domain statistics are never computed here."""
from PySide6.QtCore import QSignalBlocker
from PySide6.QtWidgets import QWidget,QVBoxLayout,QLabel,QPushButton,QComboBox,QTableView,QHeaderView


class Page(QWidget):
    def __init__(self,window,key=None):
        super().__init__();self.window=window;self.prefs=window.prefs;self.bindings=[];self.combo_bindings=[]
        self.layout=QVBoxLayout(self);self.layout.setContentsMargins(24,24,24,24);self.layout.setSpacing(12)
        self.title=self.label('nav.'+key) if key else QLabel();self.title.setObjectName('pageTitle')
        if key:self.layout.addWidget(self.title)
        self.prefs.changed.connect(self.retranslate)

    def label(self,key):
        widget=QLabel(self.prefs.text(key));widget.setWordWrap(True);self.bindings.append((widget,key,'setText'));return widget

    def button(self,key,callback=None,primary=False):
        widget=QPushButton(self.prefs.text(key));widget.setAccessibleName(self.prefs.text(key))
        self.bindings.append((widget,key,'setText'))
        if primary:widget.setObjectName('primary')
        if callback:widget.clicked.connect(callback)
        return widget

    def combo(self,items):
        widget=QComboBox()
        for key,value in items:widget.addItem(self.prefs.text(key),value)
        self.combo_bindings.append((widget,items));return widget

    def retranslate(self):
        for widget,key,method in self.bindings:
            getattr(widget,method)(self.prefs.text(key));widget.setAccessibleName(self.prefs.text(key))
        for widget,items in self.combo_bindings:
            value=widget.currentData();block=QSignalBlocker(widget);widget.clear()
            for key,data in items:widget.addItem(self.prefs.text(key),data)
            index=widget.findData(value);widget.setCurrentIndex(max(0,index));del block


def configure_table(table):
    table.horizontalHeader().setDefaultSectionSize(156)
    table.horizontalHeader().setMinimumSectionSize(88)
    table.horizontalHeader().setResizeContentsPrecision(100)
    table.setTextElideMode(__import__('PySide6.QtCore',fromlist=['Qt']).Qt.TextElideMode.ElideMiddle)
    table.setAlternatingRowColors(True);table.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
    table.setEditTriggers(QTableView.EditTrigger.NoEditTriggers);table.setWordWrap(False)
    table.horizontalHeader().setStretchLastSection(True);table.verticalHeader().setVisible(False);table.verticalHeader().setDefaultSectionSize(36)
    table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
    table.setColumnWidth(0,260)
