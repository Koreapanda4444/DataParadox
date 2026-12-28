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
    from PySide6.QtGui import QShortcut,QKeySequence
    from PySide6.QtWidgets import QApplication
    from PySide6.QtCore import Qt
    def copy_selection():
        indexes=table.selectionModel().selectedIndexes() if table.selectionModel() else []
        rows={}
        for index in indexes:
            if not table.isColumnHidden(index.column()):rows.setdefault(index.row(),[]).append((index.column(),str(index.data() or '')))
        QApplication.clipboard().setText('\n'.join('\t'.join(value for _,value in sorted(rows[row])) for row in sorted(rows)))
    shortcut=QShortcut(QKeySequence.StandardKey.Copy,table);shortcut.setContext(Qt.ShortcutContext.WidgetShortcut);shortcut.activated.connect(copy_selection)
    table.copy_selection=copy_selection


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
