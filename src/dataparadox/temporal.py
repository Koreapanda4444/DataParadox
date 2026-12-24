"""Explicit temporal analysis profiles; no undeclared window search or audit cost promises."""

from datetime import datetime,timezone
from fractions import Fraction
from zoneinfo import ZoneInfo
from typing import Literal

import polars as pl
from pydantic import Field,model_validator
from .aggregate import aggregate,comparison,metric_population
from .contracts import Contract,MetricSpec
from .data import DatasetHandle,load_dataset,ROW_ID
from .identity import fingerprint
from .numeric import exact,sign,rational
from .population import baseline_frame,make_frame


class TimeWindow(Contract):
    window_id:str
    start:str
    end_exclusive:str


class TemporalSpec(Contract):
    time_column:str
    input_timezone:str
    baseline_start:str
    baseline_end_exclusive:str
    windows:list[TimeWindow]=Field(default_factory=list)
    minimum_window_days:float=Field(default=1,gt=0,allow_inf_nan=False)
    minimum_support:str='1'
    missing_time_policy:Literal['defer','complete_case_with_accounting']='defer'
    baseline_population_filters:list=Field(default_factory=list)

    @model_validator(mode='after')
    def valid(self):
        ZoneInfo(self.input_timezone)
        if rational(self.minimum_support)<=0:raise ValueError('minimum_temporal_support_must_be_positive')
        if len({w.window_id for w in self.windows})!=len(self.windows):raise ValueError('duplicate_window_id')
        return self


def timestamp(value,zone):
    parsed=datetime.fromisoformat(str(value).replace('Z','+00:00'))
    if parsed.tzinfo is None:parsed=parsed.replace(tzinfo=ZoneInfo(zone))
    return parsed.astimezone(timezone.utc)


def _temporal_population(dataset,metric,spec):
    from .contracts import FilterNode
    filters=[FilterNode.model_validate(f) if isinstance(f,dict) else f for f in spec.baseline_population_filters]
    registered,_=metric_population(dataset,baseline_frame(dataset,filters),metric)
    if spec.time_column not in registered.frame.columns:raise ValueError('missing_time_column')
    parsed={};missing=[]
    for row in registered.frame.select(ROW_ID,spec.time_column).iter_rows(named=True):
        if row[spec.time_column] is None:missing.append(row[ROW_ID]);continue
        parsed[row[ROW_ID]]=timestamp(row[spec.time_column],spec.input_timezone)
    if missing and spec.missing_time_policy=='defer':raise ValueError('missing_time_deferred')
    start=timestamp(spec.baseline_start,spec.input_timezone);end=timestamp(spec.baseline_end_exclusive,spec.input_timezone)
    if start>=end:raise ValueError('invalid_baseline_time_range')
    ids=[key for key,value in parsed.items() if start<=value<end]
    frame=make_frame(dataset,registered.frame.filter(pl.col(ROW_ID).is_in(ids)),{'temporal_spec':spec},
                     steps=[{'operation':'declared_baseline_time_range','missing_time_rows':len(missing),'excluded_rows':registered.row_count-len(ids)}])
    return frame,parsed,start,end


def compare_time_windows(data,metric,spec):
    dataset=data if isinstance(data,DatasetHandle) else load_dataset(data)
    metric=metric if isinstance(metric,MetricSpec) else MetricSpec.model_validate(metric)
    spec=spec if isinstance(spec,TemporalSpec) else TemporalSpec.model_validate(spec)
    dataset.verify_source()
    base,parsed,start,end=_temporal_population(dataset,metric,spec)
    a,b,delta=comparison(aggregate(base.frame,metric),metric.comparison_levels)
    windows=[]
    for window in spec.windows:
        left=timestamp(window.start,spec.input_timezone);right=timestamp(window.end_exclusive,spec.input_timezone)
        if left<start or right>end or left>=right:raise ValueError('window_outside_declared_baseline')
        if (right-left).total_seconds()<spec.minimum_window_days*86400:raise ValueError('window_shorter_than_declared_minimum')
        ids=[key for key,value in parsed.items() if left<=value<right]
        selected=make_frame(dataset,base.frame.filter(pl.col(ROW_ID).is_in(ids)),{'declared_window':window})
        row={'window_id':window.window_id,'population_fingerprint':selected.population_fingerprint,
             'included_row_count':selected.row_count,'excluded_row_count':base.row_count-selected.row_count,
             'population_changed':selected.population_fingerprint!=base.population_fingerprint,'estimand_changed':'time_target_changed'}
        try:
            wa,wb,wd=comparison(aggregate(selected.frame,metric),metric.comparison_levels)
            if min(wa.denominator,wb.denominator)<rational(spec.minimum_support):raise ValueError('insufficient_window_support')
            row.update(status='evaluated',effect_delta=float(wd),effect_exact=exact(wd),A=wa.output(),B=wb.output(),
                       sign_changed=sign(wd)!=0 and sign(wd)!=sign(delta))
        except ValueError as exc:row.update(status='not_computable',reason_code=str(exc))
        windows.append(row)
    result={'artifact_schema_version':'1.7','artifact_profile':'temporal_analysis','detector_id':'D05','input_fingerprint':dataset.input_fingerprint,
            'metric_spec':metric.model_dump(),'temporal_spec':spec.model_dump(),'baseline_population_fingerprint':base.population_fingerprint,
            'baseline_effect':float(delta),'baseline_effect_exact':exact(delta),'baseline_metrics':{'A':a.output(),'B':b.output()},
            'windows':windows,'observation_status':'descriptive','validation_status':'blocked_missing_design','causal_status':'not_established',
            'minimality_status':'not_supported_temporal_cost_contract','frontier_status':'not_supported_temporal_cost_contract',
            'near_miss_status':'not_supported_temporal_claim_contract','reproduction':{'input_required':True,'recipe_fingerprint':fingerprint({'metric':metric,'time':spec})},
            'warnings':['Time dependence and seasonality require a specialized inference design.','Only supplied windows were evaluated.']}
    dataset.verify_source();return result
