"""QProcess ownership and strict, bounded IPC parsing for local analysis jobs."""

import json
from pathlib import Path
import shutil
import sys
import tempfile
from PySide6.QtCore import QObject,QProcess,Signal,QTimer
from dataparadox.configuration import atomic_write
from dataparadox.identity import byte_fingerprint
from .protocol import JobRequest,JobEvent,JobResult
from .services import validate_result_artifact


class JobManager(QObject):
    progress=Signal(object)
    completed=Signal(object,object)
    failed=Signal(object,str)
    busyChanged=Signal(bool)

    def __init__(self,parent=None):
        super().__init__(parent);self.process=None;self.request=None;self.folder=None;self.buffer=b'';self.sequence=0;self.result_event=None
        self._active=False;self.cancel_requested=False;self.last_pid=None;self.last_folder=None;self.abort_reason=None
    @property
    def busy(self):return self._active

    def start(self,action,payload,*,project_path=None,run_id=None):
        if self.busy:raise ValueError('job_already_running')
        project=getattr(self.parent(),'project',None)
        request=JobRequest(action=action,payload=payload,project_path=project_path,project_id=project.get('project_id') if project else None,run_id=run_id);folder=Path(tempfile.mkdtemp(prefix='dataparadox-job-'))
        atomic_write(folder/'request.json',request.model_dump_json()+'\n')
        self.request=request;self.folder=folder;self.last_folder=folder;self.buffer=b'';self.sequence=0;self.result_event=None;self.cancel_requested=False;self.abort_reason=None
        process=QProcess(self);self.process=process;self._active=True
        process.setProcessChannelMode(QProcess.ProcessChannelMode.SeparateChannels)
        process.readyReadStandardOutput.connect(lambda:self._read(request.job_id))
        process.readyReadStandardError.connect(lambda:process.readAllStandardError())
        process.started.connect(lambda:setattr(self,'last_pid',int(process.processId())))
        process.finished.connect(lambda code,status:self._finish(request.job_id,code))
        process.errorOccurred.connect(lambda error:self._process_error(request.job_id,error))
        if getattr(sys,'frozen',False):arguments=['--worker',str(folder/'request.json')]
        else:arguments=['-m','dataparadox.desktop.launcher','--worker',str(folder/'request.json')]
        executable=str(Path(sys.executable).with_name('DataParadoxWorker.exe' if sys.platform=='win32' else 'DataParadoxWorker')) if getattr(sys,'frozen',False) else sys.executable
        process.setProgram(executable);process.setArguments(arguments)
        self.busyChanged.emit(True);process.start();return request.job_id

    def _read(self,job_id):
        if not self._active or self.request.job_id!=job_id:return
        self.buffer+=bytes(self.process.readAllStandardOutput())
        if len(self.buffer)>65536:self._abort_protocol();return
        while b'\n' in self.buffer:
            line,self.buffer=self.buffer.split(b'\n',1)
            try:
                raw_event=json.loads(line)
                if raw_event.get('desktop_protocol_version')!=2:self._abort_protocol('protocol_version_mismatch');return
                event=JobEvent.model_validate(raw_event)
                if event.project_id!=self.request.project_id or event.run_id!=self.request.run_id:raise ValueError('event_project_or_run_mismatch')
                project=getattr(self.parent(),'project',None)
                if self.request.project_id and (not project or project.get('project_id')!=self.request.project_id):self._abort_protocol('project_changed');return
                if event.job_id!=job_id or event.sequence!=self.sequence+1:raise ValueError('event_identity_or_order')
                if event.total_count is not None and event.processed_count is not None and event.processed_count>event.total_count:raise ValueError('invalid_progress_range')
                self.sequence=event.sequence
                if event.event in ('result','failed','cancelled'):self.result_event=event
                self.progress.emit(event)
            except Exception:self._abort_protocol();return

    def _abort_protocol(self,reason='result_integrity_failed'):
        self.abort_reason=reason
        if self.process:self.process.kill()
        self.result_event=None

    def _process_error(self,job_id,error):
        if error==QProcess.ProcessError.FailedToStart:self._finish(job_id,-1)

    def _finish(self,job_id,exit_code):
        if not self._active or self.request.job_id!=job_id:return
        self._read(job_id);request=self.request;folder=self.folder;event=self.result_event;result=None;error='worker_crashed'
        try:
            if event and event.event=='cancelled':error='cancelled'
            elif event and event.event=='failed':error=event.error_code or 'operation_failed'
            elif exit_code==0 and event and event.event=='result':
                target=folder/'result.json'
                if not target.is_file() or target.is_symlink() or target.stat().st_size>128*1024*1024:raise ValueError('invalid_result_file')
                raw=target.read_bytes()
                if byte_fingerprint(raw)!=event.result_fingerprint:raise ValueError('result_fingerprint_mismatch')
                result=JobResult.model_validate_json(raw)
                if result.job_id!=job_id or result.action!=request.action or result.project_id!=request.project_id or result.run_id!=request.run_id:raise ValueError('result_identity_mismatch')
                if result.result_type=='artifact' and result.engine_validation!='validated':raise ValueError('missing_worker_validation')
            elif self.cancel_requested:error='cancelled'
        except Exception:result=None;error='result_integrity_failed'
        if self.abort_reason:result=None;error=self.abort_reason
        process=self.process;self._active=False;self.process=None;self.folder=None;self.request=None
        if process:process.deleteLater()
        shutil.rmtree(folder,ignore_errors=True)
        self.busyChanged.emit(False)
        if result:self.completed.emit(request,result)
        else:self.failed.emit(request,error)

    def cancel(self):
        if self.busy and not self.cancel_requested:
            self.cancel_requested=True;atomic_write(self.folder/'cancel.flag','cancel\n')
            job_id=self.request.job_id
            def force_if_still_running():
                if self.busy and self.request.job_id==job_id:self.process.kill()
            QTimer.singleShot(2000,self,force_if_still_running)

    def abort(self,reason='worker_crashed'):
        if self.busy:self.abort_reason=reason;self.cancel()

    def shutdown(self):
        if self.busy:
            self.cancel();self.process.kill();self.process.waitForFinished(3000)
