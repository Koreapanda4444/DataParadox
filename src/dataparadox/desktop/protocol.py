"""Desktop IPC schema is independent of engine RunArtifact 1.7."""

from typing import Literal,Any
from uuid import UUID,uuid4
from pydantic import Field,field_validator
from dataparadox.contracts import Contract,MetricSpec,ClaimSpec,ScanPolicy
from dataparadox.data import ParseOptions

Action=Literal['inspect','preview','verify_source','project_create','project_open','analyze','artifact_read','reproduce','export','bundle_reproduce','holdout']


class SourceReference(Contract):
    source_path:str
    input_fingerprint:str=Field(pattern=r'^sha256:[a-f0-9]{64}$')
    parse_options:ParseOptions=Field(default_factory=ParseOptions)


class AnalysisPayload(Contract):
    source:SourceReference
    mode:Literal['audit','scan','time_windows','aggregation','trend','missingness','small_sample','conditional','influence','ranking','multiple_testing']
    metric:MetricSpec|None=None
    claim:ClaimSpec|None=None
    policy:ScanPolicy=Field(default_factory=ScanPolicy)
    config:dict=Field(default_factory=dict)


class JobRequest(Contract):
    desktop_protocol_version:Literal[1]=1
    job_id:str=Field(default_factory=lambda:str(uuid4()))
    action:Action
    payload:dict=Field(default_factory=dict)
    project_path:str|None=None
    run_id:str|None=None

    @field_validator('job_id')
    @classmethod
    def valid_uuid(cls,value):UUID(value);return value


class JobEvent(Contract):
    desktop_protocol_version:Literal[1]=1
    job_id:str
    sequence:int=Field(ge=1)
    event:Literal['started','progress','result','failed','cancelled']
    phase:Literal['created','loading','profiling','planning','baseline','evaluating','validating','exporting','reproducing','project','done','cancelling']='created'
    processed_count:int|None=Field(default=None,ge=0)
    total_count:int|None=Field(default=None,ge=0)
    metric_index:int|None=Field(default=None,ge=0)
    status:Literal['running','completed','partial','cancelled','failed']='running'
    result_file:Literal['result.json']|None=None
    result_fingerprint:str|None=None
    error_code:str|None=None


class JobResult(Contract):
    desktop_protocol_version:Literal[1]=1
    job_id:str
    action:Action
    status:Literal['completed','partial','cancelled']='completed'
    engine_validation:Literal['validated','not_applicable']='not_applicable'
    result_type:Literal['input','preview','verification','project','artifact','reproduction','export','holdout']
    payload:dict
