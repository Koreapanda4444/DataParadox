"""Lazy private structured-result inspection with no unreachable truncated tail."""

from itertools import islice
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QTreeWidget,QTreeWidgetItem


class JsonTree(QTreeWidget):
    PAGE=200
    def __init__(self):
        super().__init__();self.pending={};self.serial=0;self.setHeaderLabels(['field','value']);self.itemExpanded.connect(self.expand_value)

    def clear(self):
        self.pending.clear();super().clear()

    def set_value(self,value):
        self.clear();self.append_page(self.invisibleRootItem(),value,0)

    def deferred(self,node,value,start):
        self.serial+=1;self.pending[self.serial]=(value,start);node.setData(0,Qt.ItemDataRole.UserRole,self.serial)
        QTreeWidgetItem(node,['…','Expand to load'])

    def append_page(self,parent,value,start):
        pairs=value.items() if isinstance(value,dict) else enumerate(value) if isinstance(value,list) else []
        for key,child in islice(pairs,start,start+self.PAGE):
            container=isinstance(child,(dict,list));node=QTreeWidgetItem(parent,[str(key),f'{len(child)} fields / items' if container else str(child)])
            if container and child:self.deferred(node,child,0)
        if isinstance(value,(dict,list)) and len(value)>start+self.PAGE:
            node=QTreeWidgetItem(parent,[f'{start+self.PAGE+1}–{min(len(value),start+2*self.PAGE)}','More items']);self.deferred(node,value,start+self.PAGE)

    def expand_value(self,item):
        identifier=item.data(0,Qt.ItemDataRole.UserRole)
        if identifier not in self.pending:return
        value,start=self.pending.pop(identifier);item.takeChildren();self.append_page(item,value,start)
