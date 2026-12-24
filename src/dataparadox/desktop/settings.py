"""Local preferences and privacy-preserving diagnostic exports."""

from datetime import datetime,timezone
from pathlib import Path
from PySide6.QtCore import QSettings
from dataparadox.configuration import atomic_write
import json


class DesktopSettings:
    def __init__(self,settings=None):self.settings=settings or QSettings('DataParadox','Desktop')
    def recent(self):return self.settings.value('recent_projects',[],type=list)[:12]
    def remember(self,path):
        path=str(Path(path).absolute());items=[p for p in self.recent() if p!=path]
        self.settings.setValue('recent_projects',[path,*items][:12]);self.settings.sync()
    def output_directory(self):return self.settings.value('output_directory',str(Path.home()/'Documents'))
    def set_output_directory(self,path):self.settings.setValue('output_directory',str(Path(path).absolute()));self.settings.sync()
    def budget(self):
        raw=self.settings.value('budget_json','{}')
        try:return json.loads(raw)
        except ValueError:return {}
    def set_budget(self,policy):self.settings.setValue('budget_json',json.dumps(policy));self.settings.sync()


class DiagnosticLog:
    ALLOWED={'application_started','project_opened','project_created','source_verified','source_changed','job_started',
             'job_completed','job_failed','job_cancelled','artifact_validated','reproduction_finished','export_finished','application_closed'}
    def __init__(self):self.events=[]
    def record(self,code,**counts):
        if code not in self.ALLOWED:raise ValueError('unsupported_diagnostic_event')
        clean={k:v for k,v in counts.items() if k in ('candidate_count','executed_count','exit_code') and type(v) in (int,float)}
        self.events.append({'time':datetime.now(timezone.utc).isoformat(),'code':code,**clean});self.events=self.events[-1000:]
    def export(self,path):
        from . import DESKTOP_VERSION
        atomic_write(path,json.dumps({'desktop_version':DESKTOP_VERSION,'diagnostic_schema_version':1,
                                      'redaction':'whitelisted_event_codes_and_numeric_counters_only','events':self.events},indent=2)+'\n')
