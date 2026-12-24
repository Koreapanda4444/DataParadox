"""Native Qt layout/DPI audit; no image manipulation or private input."""
import json,os,sys,tempfile
from pathlib import Path
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest
from dataparadox.desktop.app import MainWindow,PAGES
from dataparadox.desktop.i18n import Preferences
from dataparadox.engine import audit
from dataparadox.configuration import load_config

app=QApplication([]);root=Path(__file__).parents[1];out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True);rows=[]
artifact=audit(root/'examples/simpson.csv',load_config(root/'examples/metric.yaml'),load_config(root/'examples/claim_m010.yaml'))
with tempfile.TemporaryDirectory() as folder:
    w=MainWindow(Preferences(QSettings(folder+'/settings.ini',QSettings.Format.IniFormat)));w.show();w.display_artifact(artifact)
    for language in ('ko','en'):
        for theme in ('light','dark'):
            w.prefs.update(language=language,theme=theme,scale=1.5)
            for key,_ in PAGES:
                w.navigate(key);QTest.qWait(10)
                rows.append({'language':language,'theme':theme,'page':key,'width':w.width(),'height':w.height(),'minimum_hint':[w.minimumSizeHint().width(),w.minimumSizeHint().height()]})
            if theme=='dark':w.navigate('overview');w.grab().save(str(out/(language+'-dark.png')))
    w.close();QTest.qWait(20)
(out/'layout.json').write_text(json.dumps({'qt_platform':app.platformName(),'device_pixel_ratio':app.devicePixelRatio(),'QT_SCALE_FACTOR':os.environ.get('QT_SCALE_FACTOR','1'),'text_scale':1.5,'states':rows},indent=2))
print(json.dumps({'device_pixel_ratio':app.devicePixelRatio(),'states_checked':len(rows),'maximum_size':[max(r['width'] for r in rows),max(r['height'] for r in rows)]}))
