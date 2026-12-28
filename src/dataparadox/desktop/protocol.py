"""Desktop IPC schema is independent of engine RunArtifact 1.7."""

from typing import Literal,Any
from uuid import UUID,uuid4
from pydantic import Field,field_validator,model_validator
from dataparadox.contracts import Contract,MetricSpec,ClaimSpec,ScanPolicy
from dataparadox.data import ParseOptions

Action=Literal['inspect','preview','verify_source','project_create','project_open','analyze','artifact_read','reproduce','export','bundle_reproduce','holdout','excel_inspect','excel_preview','excel_commit','quality','prep_preview','prep_commit']


from .protocol_source import SourceReference
from .preparation_protocol import PAYLOADS

class AnalysisPayload(Contract):
    source:SourceReference
    mode:Literal['audit','scan','time_windows','aggregation','trend','missingness','small_sample','conditional','influence','ranking','multiple_testing']
    metric:MetricSpec|None=None
    claim:ClaimSpec|None=None
    policy:ScanPolicy=Field(default_factory=ScanPolicy)
    config:dict=Field(default_factory=dict)


class JobRequest(Contract):
    desktop_protocol_version:Literal[2]=2
    job_id:str=Field(default_factory=lambda:str(uuid4()))
    action:Action
    payload:dict=Field(default_factory=dict)
    project_path:str|None=None
    run_id:str|None=None
    project_id:str|None=None

    @model_validator(mode='before')
    @classmethod
    def validate_preparation(cls,value):
        if not isinstance(value,dict):return value
        value=dict(value);action=value.get('action')
        if action in PAYLOADS:
            value['payload']=PAYLOADS[action].model_validate(value.get('payload',{})).model_dump(mode='json')
            if action in ('excel_commit','prep_commit') and (not value['payload'].get('approved') or not value.get('project_path')):raise ValueError('input_approval_required')
        for key in ('project_id','run_id'):
            if value.get(key):UUID(value[key])
        return value

    @field_validator('job_id')
    @classmethod
    def valid_uuid(cls,value):UUID(value);return value


class JobEvent(Contract):
    desktop_protocol_version:Literal[2]=2
    job_id:str
    project_id:str|None=None
    run_id:str|None=None
    sequence:int=Field(ge=1)
    event:Literal['started','progress','result','failed','cancelled']
    phase:Literal['created','loading','profiling','planning','baseline','evaluating','validating','exporting','reproducing','project','done','cancelling','inspecting_workbook','preparing','quality']='created'
    processed_count:int|None=Field(default=None,ge=0)
    total_count:int|None=Field(default=None,ge=0)
    metric_index:int|None=Field(default=None,ge=0)
    status:Literal['running','completed','partial','cancelled','failed']='running'
    result_file:Literal['result.json']|None=None
    result_fingerprint:str|None=None
    error_code:str|None=None


class JobResult(Contract):
    desktop_protocol_version:Literal[2]=2
    job_id:str
    project_id:str|None=None
    run_id:str|None=None
    action:Action
    status:Literal['completed','partial','cancelled']='completed'
    engine_validation:Literal['validated','not_applicable']='not_applicable'
    result_type:Literal['input','preview','verification','project','artifact','reproduction','export','holdout','workbook','quality','preparation']
    payload:dict
