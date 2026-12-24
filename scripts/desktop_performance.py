"""Synthetic source-GUI import/page memory and event-loop measurements on Linux."""
import json,os,platform,resource,sys,tempfile,time
from pathlib import Path
from PySide6.QtCore import QSettings,QTimer
from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest
from dataparadox.desktop.app import MainWindow
from dataparadox.desktop.i18n import Preferences


def main(output):
    app=QApplication.instance() or QApplication([]);records=[]
    with tempfile.TemporaryDirectory(prefix='dataparadox-performance-') as folder:
        root=Path(folder);prefs=Preferences(QSettings(str(root/'settings.ini'),QSettings.Format.IniFormat));prefs.apply();w=MainWindow(prefs);w.show()
        def wait_idle():
            deadline=time.monotonic()+180
            while w.jobs.busy:
                if time.monotonic()>deadline:raise TimeoutError('performance_worker_timeout')
                QTest.qWait(10)
            assert w.last_error is None,w.last_error
        for rows in (100_000,1_000_000):
            source=root/f'synthetic-{rows}.csv'
            with source.open('w') as stream:
                stream.write('group,stratum,value,count\n')
                for i in range(rows):stream.write(f'{"A" if i%2 else "B"},s{i%4},{i%1000},1\n')
            assert w.create_project(root/f'{rows}.dpx',f'{rows} synthetic rows')
            ticks=[];last=[time.monotonic()];timer=QTimer();timer.setInterval(10)
            def tick():
                now=time.monotonic();ticks.append(now-last[0]);last[0]=now
            timer.timeout.connect(tick);timer.start();started=time.monotonic();w.request_import(source);wait_idle();import_seconds=time.monotonic()-started
            started=time.monotonic();w.pages['data'].load_page(rows-100);wait_idle();page_seconds=time.monotonic()-started;timer.stop()
            page=w.pages['data'].lastPage;assert page['offset']==rows-100 and len(page['rows'])==100
            records.append({'rows':rows,'columns':4,'input_bytes':source.stat().st_size,'import_profile_preview_seconds':round(import_seconds,3),'last_page_seconds':round(page_seconds,3),'visible_rows':len(page['rows']),'visible_cells':sum(map(len,page['rows'])),'gui_peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'children_peak_rss_kib':resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,'heartbeat_ticks':len(ticks),'maximum_heartbeat_gap_seconds':round(max(ticks),4)})
        w.close();QTest.qWait(50)
    result={'platform':platform.platform(),'python':platform.python_version(),'cpu':next((line.split(':',1)[1].strip() for line in Path('/proc/cpuinfo').read_text().splitlines() if line.startswith('model name')),platform.processor()),'logical_cpus':os.cpu_count(),'qt_platform':app.platformName(),'scope':'Synthetic 4-column CSV; source GUI, separate import and page workers. Peaks are cumulative process high-water marks; not analysis scalability or all desktop environments.','records':records}
    Path(output).write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))

if __name__=='__main__':main(sys.argv[1])
