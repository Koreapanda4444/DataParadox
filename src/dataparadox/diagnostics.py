"""Conditionally enabled D09-D14 descriptive diagnostics with explicit input meanings."""

from fractions import Fraction
import math
from statistics import mean

from pydantic import Field
from scipy import stats
from .interpretation import interpretation_risks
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
    base={'artifact_schema_version':'1.7','artifact_profile':'trend_analysis','detector_id':'D09','interpretation_risks':interpretation_risks(),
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


class MissingnessScenario(Contract):
    scenario_id:str
    complete_case_columns:list[str]=Field(default_factory=list)
    filters:list=Field(default_factory=list)


class MissingnessSpec(Contract):
    scenarios:list[MissingnessScenario]
    baseline_filters:list=Field(default_factory=list)


def missingness_sensitivity(data,metric,spec):
    from .contracts import MetricSpec,FilterNode
    from .aggregate import metric_population,aggregate,comparison
    from .population import baseline_frame,make_frame,apply_filters
    from .numeric import exact,sign
    import polars as pl
    dataset=data if isinstance(data,DatasetHandle) else load_dataset(data)
    metric=metric if isinstance(metric,MetricSpec) else MetricSpec.model_validate(metric)
    spec=spec if isinstance(spec,MissingnessSpec) else MissingnessSpec.model_validate(spec)
    if len({s.scenario_id for s in spec.scenarios})!=len(spec.scenarios):raise ValueError('duplicate_missingness_scenario')
    parsed_filters=[FilterNode.model_validate(f) if isinstance(f,dict) else f for f in spec.baseline_filters]
    registered,accounting=metric_population(dataset,baseline_frame(dataset,parsed_filters),metric)
    a,b,delta=comparison(aggregate(registered.frame,metric),metric.comparison_levels)
    scenarios=[]
    for scenario in spec.scenarios:
        if any(c not in registered.frame.columns or c==ROW_ID for c in scenario.complete_case_columns):raise ValueError('unknown_complete_case_column')
        filters=[FilterNode.model_validate(f) if isinstance(f,dict) else f for f in scenario.filters]
        selected=apply_filters(registered.frame,filters)
        for column in scenario.complete_case_columns:selected=selected.filter(pl.col(column).is_not_null())
        frame=make_frame(dataset,selected,{'missingness_scenario':scenario})
        result={'scenario_id':scenario.scenario_id,'population_fingerprint':frame.population_fingerprint,
                'population_changed':frame.population_fingerprint!=registered.population_fingerprint,
                'included_row_count':frame.row_count,'excluded_row_count':registered.row_count-frame.row_count,
                'claim_witness_status':'not_applicable_population_sensitivity'}
        try:
            sa,sb,sd=comparison(aggregate(frame.frame,metric),metric.comparison_levels)
            result.update(status='evaluated',effect_delta=float(sd),effect_exact=exact(sd),A=sa.output(),B=sb.output(),
                          sign_changed=sign(sd)!=0 and sign(sd)!=sign(delta))
        except ValueError as exc:result.update(status='not_computable',reason_code=str(exc))
        scenarios.append(result)
    dataset.verify_source()
    return {'artifact_schema_version':'1.7','artifact_profile':'missingness_analysis','detector_id':'D10','interpretation_risks':interpretation_risks(),
            'input_fingerprint':dataset.input_fingerprint,'metric_spec':metric.model_dump(),'missingness_spec':spec.model_dump(),
            'baseline_effect':float(delta),'baseline_effect_exact':exact(delta),'baseline_missingness_accounting':accounting,
            'scenarios':scenarios,'missingness_mechanism':'unknown','validation_status':'not_validated','causal_status':'not_established',
            'warnings':['Only explicitly requested observed-population policies were compared. Unobserved samples are not reconstructed.']}


def small_sample_diagnostics(data,metric,split,*,warning_below=30):
    from .contracts import MetricSpec
    from .aggregate import metric_population,aggregate
    from .population import baseline_frame
    from .validation import wilson_interval
    dataset=data if isinstance(data,DatasetHandle) else load_dataset(data)
    metric=metric if isinstance(metric,MetricSpec) else MetricSpec.model_validate(metric)
    if metric.kind!='binomial_rate':raise ValueError('D11_binomial_support_contract_required')
    if split not in dataset.frame.columns or split==ROW_ID:raise ValueError('missing_or_reserved_split')
    if warning_below<1:raise ValueError('invalid_warning_support')
    registered,accounting=metric_population(dataset,baseline_frame(dataset,[]),metric)
    by_split=aggregate(registered.frame,metric,split);rows=[]
    inference=metric.independence_confirmed and not any([metric.entity_id,metric.cluster_id,metric.time_column,metric.sample_weight]) and metric.grain!='longitudinal'
    for (category,group),value in sorted(by_split.items(),key=lambda item:str(item[0])):
        interval=None
        if inference:
            try:interval=wilson_interval(int(value.numerator),int(value.denominator))
            except ValueError:pass
        rows.append({'stratum_key':category,'comparison_level':group,'metric':value.output(),
                     'support_warning':value.denominator<warning_below,'observed_extreme_rate':value.value in (0,1),
                     'wilson_interval':interval,'validation_status':'not_validated' if interval is None else 'interval_estimated_not_confirmed'})
    dataset.verify_source()
    return {'artifact_schema_version':'1.7','artifact_profile':'small_sample_analysis','detector_id':'D11','interpretation_risks':interpretation_risks(),'input_fingerprint':dataset.input_fingerprint,
            'metric_spec':metric.model_dump(),'split_column':split,'warning_below':warning_below,'cells':rows,
            'missingness_accounting':accounting,'validation_status':'not_validated','causal_status':'not_established',
            'warnings':['The warning threshold is a configurable policy, not a universal statistical cutoff. Extreme observed proportions do not prove an error.']}


class ConditionalProbabilitySpec(Contract):
    event_a_column:str
    event_b_column:str
    event_a_positive_label:str
    event_a_negative_label:str
    event_b_positive_label:str
    event_b_negative_label:str
    event_a_definition:str
    event_b_definition:str
    observation_unit:str
    count_column:str|None=None
    semantics_confirmed:bool=False


def conditional_probabilities(data,spec):
    from .numeric import integer,exact
    dataset=data if isinstance(data,DatasetHandle) else load_dataset(data)
    spec=spec if isinstance(spec,ConditionalProbabilitySpec) else ConditionalProbabilitySpec.model_validate(spec)
    if not spec.semantics_confirmed:raise ValueError('event_definitions_need_confirmation')
    if not spec.event_a_definition or not spec.event_b_definition or not spec.observation_unit:raise ValueError('event_and_unit_definitions_required')
    if spec.event_a_positive_label==spec.event_a_negative_label or spec.event_b_positive_label==spec.event_b_negative_label:
        raise ValueError('event_positive_and_negative_labels_must_differ')
    columns=[spec.event_a_column,spec.event_b_column]+([spec.count_column] if spec.count_column else [])
    if len(set(columns))!=len(columns) or any(c not in dataset.frame.columns or c==ROW_ID for c in columns):raise ValueError('invalid_event_columns')
    cells={(a,b):0 for a in (False,True) for b in (False,True)};missing=0
    for row in dataset.frame.select(columns).iter_rows(named=True):
        if any(row[c] is None for c in columns):missing+=1;continue
        a,b=str(row[spec.event_a_column]),str(row[spec.event_b_column])
        if a not in (spec.event_a_positive_label,spec.event_a_negative_label) or b not in (spec.event_b_positive_label,spec.event_b_negative_label):
            raise ValueError('unknown_event_label')
        weight=integer(row[spec.count_column]) if spec.count_column else 1
        if weight<0:raise ValueError('negative_joint_count')
        cells[(a==spec.event_a_positive_label,b==spec.event_b_positive_label)]+=weight
    total=sum(cells.values());a_total=cells[(True,True)]+cells[(True,False)];b_total=cells[(True,True)]+cells[(False,True)]
    def probability(x,n):return {'value':float(Fraction(x,n)),'value_exact':exact(Fraction(x,n)),'denominator':n} if n else {'value':None,'status':'not_computable_zero_condition_support'}
    probabilities={'P_A':probability(a_total,total),'P_B':probability(b_total,total),
                   'P_A_given_B':probability(cells[(True,True)],b_total),'P_B_given_A':probability(cells[(True,True)],a_total)}
    dataset.verify_source()
    return {'artifact_schema_version':'1.7','artifact_profile':'conditional_probability_analysis','detector_id':'D12','interpretation_risks':interpretation_risks(),
            'input_fingerprint':dataset.input_fingerprint,'conditional_probability_spec':spec.model_dump(),'total_support':total,
            'excluded_missing_rows':missing,'probabilities':probabilities,'validation_status':'not_applicable','causal_status':'not_established',
            'warnings':['P(A|B) and P(B|A) have different denominators. Observed base rates are not causal probabilities.']}
