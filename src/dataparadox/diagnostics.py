"""Conditionally enabled D09-D14 descriptive diagnostics with explicit input meanings."""

from fractions import Fraction
import math
from statistics import mean

from pydantic import Field
from scipy import stats
from .contracts import Contract
from .data import DatasetHandle,load_dataset,ROW_ID
from .identity import fingerprint
from .numeric import rational
from .temporal import timestamp


class TrendSpec(Contract):
    time_column:str
    x_column:str
    y_column:str
    input_timezone:str
    minimum_observations:int=Field(default=8,ge=4)
    require_regular_time:bool=True
    missing_policy:str='defer'
    correlation_reduction_threshold:float=Field(default=.3,ge=0,le=2,allow_inf_nan=False)


def trend_correlation(data,spec):
    dataset=data if isinstance(data,DatasetHandle) else load_dataset(data)
    spec=spec if isinstance(spec,TrendSpec) else TrendSpec.model_validate(spec)
    columns=[spec.time_column,spec.x_column,spec.y_column]
    if len(set(columns))!=3 or any(c not in dataset.frame.columns or c==ROW_ID for c in columns):raise ValueError('trend_requires_distinct_existing_time_and_numeric_columns')
    rows=[];excluded=0
    for row in dataset.frame.select(columns).iter_rows(named=True):
        if any(row[c] is None for c in columns):
            if spec.missing_policy!='complete_case_with_accounting':raise ValueError('missing_trend_inputs_deferred')
            excluded+=1;continue
        rows.append((timestamp(row[spec.time_column],spec.input_timezone),float(rational(row[spec.x_column])),float(rational(row[spec.y_column]))))
    rows.sort(key=lambda r:r[0])
    if len(rows)<spec.minimum_observations:raise ValueError('insufficient_trend_observations')
    times=[(row[0]-rows[0][0]).total_seconds() for row in rows]
    gaps=[b-a for a,b in zip(times,times[1:])]
    if min(gaps)<=0:raise ValueError('duplicate_or_nonincreasing_time_points')
    regular=max(gaps)-min(gaps)<1e-6
    if spec.require_regular_time and not regular:raise ValueError('irregular_time_requires_explicit_review')
    x=[r[1] for r in rows];y=[r[2] for r in rows]
    base={'artifact_schema_version':'1.7','artifact_profile':'trend_analysis','detector_id':'D09',
          'input_fingerprint':dataset.input_fingerprint,'trend_spec':spec.model_dump(),'valid_row_count':len(rows),'excluded_row_count':excluded,
          'time_grid_regular':regular,'validation_status':'blocked_missing_design','causal_status':'not_established',
          'inference_scope':'descriptive_only','recipe_fingerprint':fingerprint(spec)}
    if len(set(x))<2 or len(set(y))<2:return base|{'status':'not_computable','reason_code':'constant_input'}
    before=float(stats.pearsonr(x,y).statistic)
    fitted_x=stats.linregress(times,x);fitted_y=stats.linregress(times,y)
    rx=[value-(fitted_x.intercept+fitted_x.slope*t) for t,value in zip(times,x)]
    ry=[value-(fitted_y.intercept+fitted_y.slope*t) for t,value in zip(times,y)]
    if max(rx)-min(rx)<1e-12 or max(ry)-min(ry)<1e-12:
        return base|{'status':'not_computable_after_detrending','raw_correlation':before,'reason_code':'zero_residual_variation'}
    after=float(stats.pearsonr(rx,ry).statistic)
    reduction=abs(before)-abs(after)
    dataset.verify_source()
    return base|{'status':'evaluated','raw_correlation':before,'linear_detrended_correlation':after,
                 'absolute_correlation_reduction':reduction,'sensitivity_observed':reduction>spec.correlation_reduction_threshold,
                 'linear_trend_slopes_per_second':{'x':float(fitted_x.slope),'y':float(fitted_y.slope)},
                 'warnings':['Linear detrending is a declared sensitivity analysis, not proof that the original association was false or causal.']}
