from pathlib import Path
import os
from PySide6.QtCore import QTimer
from dataparadox.desktop.jobs import JobManager


def test_jobs_are_separate_processes_and_leave_event_loop_responsive(qtbot):
    manager=JobManager();events=[];results=[];failures=[];ticks=[]
    manager.progress.connect(events.append);manager.completed.connect(lambda request,result:results.append(result));manager.failed.connect(lambda request,code:failures.append(code))
    timer=QTimer();timer.setInterval(10);timer.timeout.connect(lambda:ticks.append(1));timer.start()
    source=Path(__file__).parents[2]/'examples/simpson.csv'
    manager.start('inspect',{'path':str(source)})
    qtbot.waitUntil(lambda:bool(results or failures),timeout=30000);timer.stop()
    assert not failures and results[0].payload['profile']['row_count']==4
    assert manager.last_pid!=os.getpid() and len(ticks)>5 and not manager.busy
    assert events[0].event=='started' and events[-1].event=='result'
    assert not manager.last_folder.exists()
