"""Structural profile and capability display. All plotted counts come from input services."""

from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QLabel,QTableView,QComboBox,QTabWidget
import pyqtgraph as pg
from .models import ReadOnlyTableModel
from .widgets import configure_table


class ProfileView(QWidget):
    def __init__(self,prefs):
        super().__init__();self.prefs=prefs;self.metadata=None
        layout=QVBoxLayout(self);self.summary=QLabel('—');layout.addWidget(self.summary)
        self.table=QTableView();configure_table(self.table);self.model=ReadOnlyTableModel();self.model.setParent(self.table);self.table.setModel(self.model);layout.addWidget(self.table,2)
        self.column=QComboBox();self.column.setAccessibleName(prefs.text('distribution'));layout.addWidget(self.column)
        self.notice=QLabel(prefs.text('sample_notice'));self.notice.setWordWrap(True);layout.addWidget(self.notice)
        self.chart=pg.PlotWidget();self.chart.setMinimumHeight(140);self.chart.setBackground('w');self.chart.setLabel('left','count');layout.addWidget(self.chart,1)
        self.capabilities=QTableView();configure_table(self.capabilities);self.capabilityModel=ReadOnlyTableModel();self.capabilityModel.setParent(self.capabilities);self.capabilities.setModel(self.capabilityModel);layout.addWidget(self.capabilities,1)
        self.column.currentTextChanged.connect(self.show_distribution);prefs.changed.connect(self.retranslate)

    def clear_input(self):
        self.metadata=None;self.summary.setText('—');self.model.replace([],[]);self.capabilityModel.replace([],[]);self.column.clear();self.show_distribution('')

    def apply_metadata(self,metadata):
        self.metadata=metadata;self.retranslate()
        self.column.clear();self.column.addItems(metadata['columns'])
        rows=[[c.get(k) for k in ('kind','grain','calculation_support','direction_support','inference_support')] for c in metadata['metric_capabilities']]
        self.capabilityModel.replace(['kind','grain','calculation_support','direction_support','inference_support'],rows)

    def retranslate(self):
        self.notice.setText(self.prefs.text('sample_notice'))
        if self.metadata:
            profile=self.metadata['profile'];self.summary.setText(f"{self.prefs.text('row_count')}: {profile['row_count']:,} · {self.prefs.text('column_count')}: {profile['column_count']} · {self.prefs.state('needs_confirmation')}")
            self.model.replace([self.prefs.text(k) for k in ('column','physical_type','technical_type','null_count','unique_count')],
                [[c[k] for k in ('column','physical_type','technical_type','null_count','unique_nonnull')] for c in profile['columns']])

    def show_distribution(self,column):
        self.chart.clear();self.chart.getAxis('bottom').setTicks([]);self.chart.setRange(xRange=(0,1),yRange=(0,1),padding=0);self.chart.enableAutoRange()
        if not self.metadata:return
        data=self.metadata['distributions'].get(column,{}).get('items',[])
        if data:
            xs=list(range(len(data)));self.chart.addItem(pg.BarGraphItem(x=xs,height=[row['count'] for row in data],width=.7,brush='#8463b8'))
            self.chart.getAxis('bottom').setTicks([[(i,row['label'][:24]) for i,row in enumerate(data)]])
