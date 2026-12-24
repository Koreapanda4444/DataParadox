"""Native high-DPI widget styling; status is always expressed in text as well as color."""
from PySide6.QtCore import Qt


def apply_theme(app,mode='system',scale=1.0):
    dark=mode=='dark' or (mode=='system' and app.styleHints().colorScheme()==Qt.ColorScheme.Dark)
    c=({'bg':'#151821','panel':'#1e2330','input':'#252c3b','fg':'#eef1f8','muted':'#b6bfd2','line':'#394256','accent':'#b9a1ff','selected':'#44395f'}
       if dark else {'bg':'#f3f5fa','panel':'#ffffff','input':'#f7f8fc','fg':'#172238','muted':'#52617a','line':'#ced6e5','accent':'#6443a7','selected':'#e7def8'})
    app.setStyleSheet(f'''
      QWidget {{ color:{c['fg']}; background:{c['bg']}; font-size:{10.5*scale}pt; }}
      QLabel, QCheckBox {{ background:transparent; }}
      QMainWindow, QStackedWidget {{ background:{c['bg']}; }}
      QFrame#header {{ background:{c['panel']}; border-bottom:1px solid {c['line']}; padding:10px; }}
      QLabel#brand {{ font-size:23px; font-weight:700; color:{c['accent']}; }}
      QLabel#pageTitle {{ font-size:24px; font-weight:700; padding-bottom:8px; }}
      QLabel#muted, QLabel#emptyState {{ color:{c['muted']}; }}
      QFrame#card, QGroupBox {{ background:{c['panel']}; border:1px solid {c['line']}; border-radius:9px; margin-top:12px; padding:14px; }}
      QGroupBox::title {{ subcontrol-origin:margin; left:14px; padding:0 5px; }}
      QListWidget#navigation {{ background:{c['panel']}; border:0; padding:10px 6px; }}
      QListWidget#navigation::item {{ min-height:35px; padding:5px 10px; border-radius:7px; }}
      QListWidget#navigation::item:selected {{ background:{c['selected']}; color:{c['accent']}; font-weight:600; }}
      QPushButton, QToolButton {{ background:{c['panel']}; border:1px solid {c['line']}; border-radius:6px; padding:7px 13px; min-height:20px; }}
      QPushButton:hover {{ border-color:{c['accent']}; }}
      QPushButton#primary {{ background:{c['accent']}; color:{'#16121f' if dark else '#ffffff'}; font-weight:700; }}
      QPushButton:disabled {{ color:{c['muted']}; }}
      QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QPlainTextEdit {{ background:{c['input']}; border:1px solid {c['line']}; border-radius:5px; padding:5px; min-height:22px; }}
      QLineEdit:focus, QComboBox:focus, QPushButton:focus {{ border:2px solid {c['accent']}; }}
      QTableView, QTreeWidget {{ background:{c['panel']}; alternate-background-color:{c['input']}; border:1px solid {c['line']}; gridline-color:{c['line']}; selection-background-color:{c['selected']}; }}
      QHeaderView::section {{ background:{c['input']}; padding:7px; border:0; border-bottom:1px solid {c['line']}; font-weight:600; }}
      QTabWidget::pane {{ border:1px solid {c['line']}; border-radius:5px; }}
      QTabBar::tab {{ padding:9px 14px; }} QTabBar::tab:selected {{ color:{c['accent']}; border-bottom:2px solid {c['accent']}; }}
      QProgressBar {{ border:1px solid {c['line']}; border-radius:5px; text-align:center; }}
      QProgressBar::chunk {{ background:{c['accent']}; }}
      QToolTip {{ background:{c['panel']}; color:{c['fg']}; border:1px solid {c['line']}; }}
    ''')
