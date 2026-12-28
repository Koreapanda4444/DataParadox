"""Native high-DPI widget styling; status is always expressed in text as well as color."""
from PySide6.QtCore import Qt

SPACING = 8
PAGE_MARGIN = 24
ROW_HEIGHT = 36
PALETTES = {
    'light': {'bg':'#f6f7fa','panel':'#ffffff','input':'#f1f3f7','fg':'#182033','muted':'#536077','line':'#d5dbe5','accent':'#6846b5','selected':'#ebe4fa'},
    'dark': {'bg':'#14171f','panel':'#1d222d','input':'#272e3b','fg':'#f0f2f7','muted':'#bcc6d8','line':'#465165','accent':'#c5afff','selected':'#403451'},
}



def apply_theme(app,mode='system',scale=1.0):
    dark=mode=='dark' or (mode=='system' and app.styleHints().colorScheme()==Qt.ColorScheme.Dark)
    c=PALETTES['dark' if dark else 'light']
    app.setStyleSheet(f'''
      QWidget {{ color:{c['fg']}; background:{c['bg']}; font-size:{11*scale}pt; }}
      QLabel, QCheckBox {{ background:transparent; }}
      QMainWindow, QStackedWidget {{ background:{c['bg']}; }}
      QFrame#header {{ background:{c['panel']}; border-bottom:1px solid {c['line']}; padding:10px; }}
      QLabel#brand {{ font-size:{19*scale}pt; font-weight:700; color:{c['accent']}; }}
      QLabel#pageTitle {{ font-size:{20*scale}pt; font-weight:700; padding-bottom:8px; }}
      QLabel#muted, QLabel#emptyState {{ color:{c['muted']}; }}
      QFrame#card, QGroupBox {{ background:{c['panel']}; border:1px solid {c['line']}; border-radius:8px; margin-top:12px; padding:16px; }}
      QGroupBox::title {{ subcontrol-origin:margin; left:14px; padding:0 5px; }}
      QListWidget#navigation {{ background:{c['panel']}; border:0; padding:10px 6px; }}
      QListWidget#navigation::item {{ min-height:35px; padding:5px 10px; border-radius:7px; }}
      QListWidget#navigation::item:selected {{ background:{c['selected']}; color:{c['accent']}; font-weight:600; }}
      QPushButton, QToolButton {{ background:{c['panel']}; border:1px solid {c['line']}; border-radius:6px; padding:7px 13px; min-height:20px; }}
      QPushButton:hover {{ border-color:{c['accent']}; }}
      QPushButton#primary {{ background:{c['accent']}; color:{'#16121f' if dark else '#ffffff'}; font-weight:700; }}
      QPushButton:disabled {{ color:{c['muted']}; }}
      QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QPlainTextEdit {{ background:{c['input']}; border:1px solid {c['line']}; border-radius:5px; padding:5px; min-height:22px; }}
      QLineEdit:focus, QComboBox:focus, QPushButton:focus, QTableView:focus, QTreeWidget:focus, QCheckBox:focus, QTabBar:focus {{ border:2px solid {c['accent']}; }}
      QTableView, QTreeWidget {{ background:{c['panel']}; alternate-background-color:{c['input']}; border:1px solid {c['line']}; gridline-color:{c['line']}; selection-background-color:{c['selected']}; }}
      QHeaderView::section {{ background:{c['input']}; padding:7px; border:0; border-bottom:1px solid {c['line']}; font-weight:600; }}
      QTabWidget::pane {{ border:1px solid {c['line']}; border-radius:5px; }}
      QTabBar::tab {{ padding:9px 14px; }} QTabBar::tab:selected {{ color:{c['accent']}; border-bottom:2px solid {c['accent']}; }}
      QProgressBar {{ border:1px solid {c['line']}; border-radius:5px; text-align:center; }}
      QProgressBar::chunk {{ background:{c['accent']}; }}
      QLabel#heroValue {{ font-size:{28*scale}pt; font-weight:700; }}
      QLabel#sectionTitle {{ font-size:{13*scale}pt; font-weight:600; }}
      QLabel#warning {{ color:{'#ffcf86' if dark else '#865000'}; }}
      QScrollArea {{ border:0; }}
      QToolTip {{ background:{c['panel']}; color:{c['fg']}; border:1px solid {c['line']}; }}
    ''')
