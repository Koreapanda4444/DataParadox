"""Read-only presentation models, keeping rows bounded and references intact."""

from PySide6.QtCore import QAbstractTableModel,Qt
from decimal import Decimal, InvalidOperation


class ReadOnlyTableModel(QAbstractTableModel):
    def __init__(self,headers=(),rows=(),parent=None):
        super().__init__(parent);self.headers=list(headers);self.rows=list(rows);self.source_rows=list(range(len(self.rows)))
    def replace(self,headers,rows):
        self.beginResetModel();self.headers=list(headers);self.rows=list(rows);self.source_rows=list(range(len(self.rows)));self.endResetModel()
    def rowCount(self,parent=None):return 0 if parent is not None and parent.isValid() else len(self.rows)
    def columnCount(self,parent=None):return 0 if parent is not None and parent.isValid() else len(self.headers)
    def data(self,index,role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid() or not 0<=index.row()<len(self.rows) or not 0<=index.column()<len(self.headers):return None
        value=self.rows[index.row()][index.column()]
        if role==Qt.ItemDataRole.UserRole:return self.source_rows[index.row()]
        if role in (Qt.ItemDataRole.DisplayRole,Qt.ItemDataRole.ToolTipRole,Qt.ItemDataRole.AccessibleTextRole):
            formatter=getattr(self,'formatters',{}).get(index.column())
            return formatter(value,self.rows[index.row()]) if formatter else '—' if value is None else str(value)
        if role==Qt.ItemDataRole.TextAlignmentRole:
            try:Decimal(str(value));numeric=True
            except (InvalidOperation,ValueError):numeric=False
            return (Qt.AlignmentFlag.AlignRight if numeric else Qt.AlignmentFlag.AlignLeft)|Qt.AlignmentFlag.AlignVCenter
    def headerData(self,section,orientation,role=Qt.ItemDataRole.DisplayRole):
        if role not in (Qt.ItemDataRole.DisplayRole,Qt.ItemDataRole.ToolTipRole,Qt.ItemDataRole.AccessibleTextRole):return None
        if orientation!=Qt.Orientation.Horizontal:return str(section+1)
        label=str(self.headers[section])
        if role==Qt.ItemDataRole.ToolTipRole:return label
        parent=self.parent();window=parent.window() if parent and hasattr(parent,'window') else None
        prefs=getattr(window,'prefs',None)
        if prefs and not isinstance(self,PreviewTableModel):
            from .i18n import STRINGS
            if label in STRINGS:return prefs.text(label)
        return label
    def source_row(self,row):return self.source_rows[row] if 0<=row<len(self.source_rows) else -1
    def sort(self,column,order=Qt.SortOrder.AscendingOrder):
        if not 0<=column<len(self.headers):return
        def key(item):
            value=item[0][column]
            if value is None:return (2,'')
            try:return (0,Decimal(str(value)))
            except (InvalidOperation,ValueError):return (1,str(value).casefold())
        old=self.persistentIndexList();keys=[(self.source_row(i.row()),i.column()) for i in old]
        self.layoutAboutToBeChanged.emit()
        pairs=sorted(zip(self.rows,self.source_rows),key=key,reverse=order==Qt.SortOrder.DescendingOrder)
        self.rows=[r for r,_ in pairs];self.source_rows=[s for _,s in pairs]
        self.changePersistentIndexList(old,[self.index(self.source_rows.index(r),c) for r,c in keys])
        self.layoutChanged.emit()
    def flags(self,index):return Qt.ItemFlag.ItemIsSelectable|Qt.ItemFlag.ItemIsEnabled


class PreviewTableModel(ReadOnlyTableModel):
    def apply_page(self,page):
        from .preview import MAX_PAGE_ROWS,MAX_PAGE_CELLS,MAX_PAGE_COLUMNS
        rows=page['rows'];columns=page['columns']
        if len(rows)>MAX_PAGE_ROWS or len(columns)>MAX_PAGE_COLUMNS or len(rows)*len(columns)>MAX_PAGE_CELLS:
            raise ValueError('preview_display_budget_exceeded')
        self.replace(columns,rows)
