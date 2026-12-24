"""Structured, recursive AST editor. User input is data, never executable expressions."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QTreeWidget,QTreeWidgetItem,QComboBox,QLineEdit,QPushButton
from dataparadox.contracts import FilterNode


class FilterEditor(QWidget):
    def __init__(self,prefs):
        super().__init__();self.prefs=prefs;self.columns=[];layout=QVBoxLayout(self)
        self.tree=QTreeWidget();self.tree.setHeaderLabels([prefs.text('column'),prefs.text('operator'),prefs.text('value'),'type']);layout.addWidget(self.tree)
        controls=QHBoxLayout();self.addButton=QPushButton(prefs.text('add_filter'));self.groupButton=QPushButton(prefs.text('add_group'));self.removeButton=QPushButton(prefs.text('remove'))
        self.groupKind=QComboBox();self.groupKind.addItems(['and','or','not'])
        for w in (self.addButton,self.groupKind,self.groupButton,self.removeButton):controls.addWidget(w)
        layout.addLayout(controls);self.addButton.clicked.connect(lambda:self.add_condition());self.groupButton.clicked.connect(self.add_group);self.removeButton.clicked.connect(self.remove_selected)
        prefs.changed.connect(self.retranslate)

    def retranslate(self):
        self.tree.setHeaderLabels([self.prefs.text('column'),self.prefs.text('operator'),self.prefs.text('value'),'type'])
        self.addButton.setText(self.prefs.text('add_filter'));self.groupButton.setText(self.prefs.text('add_group'));self.removeButton.setText(self.prefs.text('remove'))

    def set_columns(self,columns):self.columns=list(columns)

    def _parent(self):
        selected=self.tree.currentItem()
        return selected if selected and selected.data(0,Qt.ItemDataRole.UserRole)=='group' else self.tree.invisibleRootItem()

    def add_condition(self,node=None,parent=None):
        parent=parent or self._parent();item=QTreeWidgetItem(parent);item.setData(0,Qt.ItemDataRole.UserRole,'leaf')
        column=QComboBox();column.addItems(self.columns)
        op=QComboBox();op.addItems(['eq','ne','lt','le','gt','ge','in','is_null'])
        value=QLineEdit();kind=QComboBox();kind.addItems(['text','integer','number','boolean'])
        for i,w in enumerate((column,op,value,kind)):self.tree.setItemWidget(item,i,w)
        if node:
            column.setCurrentText(node.column);op.setCurrentText(node.op);raw=node.value
            if isinstance(raw,list):value.setText(','.join(str(v) for v in raw));raw=raw[0] if raw else ''
            elif raw is not None:value.setText(str(raw))
            kind.setCurrentText('boolean' if isinstance(raw,bool) else 'integer' if isinstance(raw,int) else 'number' if isinstance(raw,float) else 'text')
        parent.setExpanded(True);return item

    def add_group(self,*_,node=None,parent=None):
        parent=parent or self._parent();item=QTreeWidgetItem(parent);item.setData(0,Qt.ItemDataRole.UserRole,'group')
        item.setText(0,node.op if node else self.groupKind.currentText());item.setExpanded(True)
        if node:
            for child in node.children:
                if child.op in ('and','or','not'):self.add_group(node=child,parent=item)
                else:self.add_condition(child,parent=item)
        return item

    def remove_selected(self):
        item=self.tree.currentItem()
        if item:(item.parent() or self.tree.invisibleRootItem()).removeChild(item)

    def filters(self):
        def read(item):
            if item.data(0,Qt.ItemDataRole.UserRole)=='group':return FilterNode(op=item.text(0),children=[read(item.child(i)) for i in range(item.childCount())])
            column,op,value,kind=[self.tree.itemWidget(item,i) for i in range(4)]
            def convert(text):
                if kind.currentText()=='integer':return int(text)
                if kind.currentText()=='number':return float(text)
                if kind.currentText()=='boolean':
                    if text.lower() not in ('true','false'):raise ValueError('invalid_boolean_filter')
                    return text.lower()=='true'
                return text
            raw=None if op.currentText()=='is_null' else ([convert(v.strip()) for v in value.text().split(',')] if op.currentText()=='in' else convert(value.text()))
            return FilterNode(op=op.currentText(),column=column.currentText(),value=raw)
        return [read(self.tree.topLevelItem(i)).model_dump() for i in range(self.tree.topLevelItemCount())]

    def load_filters(self,filters):
        self.tree.clear()
        for raw in filters:
            node=FilterNode.model_validate(raw)
            if node.op in ('and','or','not'):self.add_group(node=node,parent=self.tree.invisibleRootItem())
            else:self.add_condition(node,parent=self.tree.invisibleRootItem())
