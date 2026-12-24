"""Read-only presentation models, keeping rows bounded and references intact."""

from PySide6.QtCore import QAbstractTableModel,Qt


class ReadOnlyTableModel(QAbstractTableModel):
    def __init__(self,headers=(),rows=(),parent=None):
        super().__init__(parent);self.headers=list(headers);self.rows=list(rows)
    def replace(self,headers,rows):
        self.beginResetModel();self.headers=list(headers);self.rows=list(rows);self.endResetModel()
    def rowCount(self,parent=None):return 0 if parent is not None and parent.isValid() else len(self.rows)
    def columnCount(self,parent=None):return 0 if parent is not None and parent.isValid() else len(self.headers)
    def data(self,index,role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid() or not 0<=index.row()<len(self.rows) or not 0<=index.column()<len(self.headers):return None
        value=self.rows[index.row()][index.column()]
        if role in (Qt.ItemDataRole.DisplayRole,Qt.ItemDataRole.ToolTipRole):return '—' if value is None else str(value)
        if role==Qt.ItemDataRole.TextAlignmentRole:return Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignVCenter
    def headerData(self,section,orientation,role=Qt.ItemDataRole.DisplayRole):
        if role!=Qt.ItemDataRole.DisplayRole:return None
        return str(self.headers[section]) if orientation==Qt.Orientation.Horizontal else str(section+1)
    def flags(self,index):return Qt.ItemFlag.ItemIsSelectable|Qt.ItemFlag.ItemIsEnabled


class PreviewTableModel(ReadOnlyTableModel):
    def apply_page(self,page):
        from .preview import MAX_PAGE_ROWS,MAX_PAGE_CELLS,MAX_PAGE_COLUMNS
        rows=page['rows'];columns=page['columns']
        if len(rows)>MAX_PAGE_ROWS or len(columns)>MAX_PAGE_COLUMNS or len(rows)*len(columns)>MAX_PAGE_CELLS:
            raise ValueError('preview_display_budget_exceeded')
        self.replace(columns,rows)
