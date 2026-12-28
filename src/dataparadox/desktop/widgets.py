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
            block=QSignalBlocker(widget)
            draft=widget.currentText() if widget.isEditable() else None
            for index,(key,data) in enumerate(items):
                if index<widget.count():widget.setItemText(index,self.prefs.text(key))
            if draft is not None:widget.setEditText(draft)
            del block
        # Keep selection and scroll when subclasses rebuild translated projections.
        from PySide6.QtCore import QTimer
        snapshots=[]
        for table in self.findChildren(QTableView):
            model=table.model()
            if not model:continue
            selected=[index.data(__import__('PySide6.QtCore',fromlist=['Qt']).Qt.ItemDataRole.UserRole) for index in table.selectionModel().selectedRows()]
            snapshots.append((table,selected,table.verticalScrollBar().value(),table.horizontalScrollBar().value()))
        def restore():
            import shiboken6
            from PySide6.QtCore import Qt
            for table,selected,v,h in snapshots:
                if not shiboken6.isValid(table):continue
                model=table.model()
                for row in range(model.rowCount()):
                    if model.index(row,0).data(Qt.ItemDataRole.UserRole) in selected:table.selectRow(row)
                table.verticalScrollBar().setValue(v);table.horizontalScrollBar().setValue(h)
        QTimer.singleShot(0,self,restore)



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


class EmptyState(QWidget):
    """A named state plus a recovery action, never an unexplained blank table."""
    def __init__(self,prefs,message,action,callback,parent=None):
        super().__init__(parent);self.prefs=prefs;self.message=message;self.action=action
        layout=QVBoxLayout(self);self.title=QLabel();self.title.setWordWrap(True)
        self.button=QPushButton();self.button.clicked.connect(callback)
        layout.addWidget(self.title);layout.addWidget(self.button);prefs.changed.connect(self.retranslate);self.retranslate()
    def retranslate(self):
        self.title.setText(self.prefs.text(self.message));self.button.setText(self.prefs.text(self.action))
        self.setAccessibleName(self.prefs.text(self.message));self.button.setAccessibleName(self.prefs.text(self.action))
