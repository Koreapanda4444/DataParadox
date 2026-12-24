"""D04 robust-estimator and leave-one-observation-unit sensitivity diagnostics."""

from fractions import Fraction
from .aggregate import aggregate,comparison
from .data import ROW_ID
from .identity import fingerprint
from .numeric import rational,integer,exact,sign,NumericError


def _frequency_median(values):
    pairs=sorted(values);n=sum(weight for _,weight in pairs)
    targets=[(n-1)//2,n//2];results=[];index=0
    for value,weight in pairs:
        for target in targets[len(results):]:
            if index<=target<index+weight:results.append(value)
            else:break
        index+=weight
    return sum(results,Fraction(0))/2


def influence_diagnostic(frame,metric):
    if metric.kind!='arithmetic_mean':raise ValueError('D04_requires_arithmetic_mean')
    totals=aggregate(frame,metric);a,b,delta=comparison(totals,metric.comparison_levels)
    medians=None
    if metric.grain!='aggregated':
        medians={}
        for group in metric.comparison_levels:
            values=[(rational(row[metric.value_column]),integer(row[metric.frequency_weight]) if metric.frequency_weight else 1)
                    for row in frame.iter_rows(named=True) if str(row[metric.comparison_column])==group]
            medians[group]=_frequency_median(values)
    median_delta=medians[metric.comparison_levels[0]]-medians[metric.comparison_levels[1]] if medians else None
    unit=metric.cluster_id or metric.entity_id or ROW_ID
    if metric.grain=='longitudinal' and not (metric.entity_id or metric.cluster_id):
        return {'status':'blocked_missing_design','reason_code':'influence_unit_not_defined'}
    grouped=aggregate(frame,metric,unit)
    omitted=sorted({key for key,_ in grouped},key=str)
    scenarios=[];not_computable=0
    for key in omitted:
        remaining=[]
        for group in metric.comparison_levels:
            base=totals[(None,group)];removed=grouped.get((key,group))
            n=base.denominator-(removed.denominator if removed else 0)
            x=base.numerator-(removed.numerator if removed else 0)
            if n<=0:break
            remaining.append(x/n)
        if len(remaining)!=2:
            not_computable+=1;continue
        effect=remaining[0]-remaining[1]
        scenarios.append({'omitted_unit':str(key),'effect_delta':float(effect),'effect_exact':exact(effect),
                          'sign_changed':sign(effect)!=0 and sign(effect)!=sign(delta)})
    scenarios.sort(key=lambda r:(-abs(Fraction(**r['effect_exact'])-delta),r['omitted_unit']))
    return {'status':'evaluated','baseline_effect':float(delta),'baseline_effect_exact':exact(delta),
            'median_effect':float(median_delta) if median_delta is not None else None,
            'median_effect_exact':exact(median_delta) if median_delta is not None else None,
            'median_status':'computed' if medians else 'not_computable_from_aggregate', 'estimator_changed':True,
            'leave_one_unit_out':{'unit_column':unit,'evaluated_count':len(scenarios),'not_computable_count':not_computable,
                                  'flipped_count':sum(r['sign_changed'] for r in scenarios),'most_influential':scenarios[:3]},
            'sensitive':bool(median_delta is not None and delta*median_delta<0) or any(r['sign_changed'] for r in scenarios),
            'original_rows_modified':False,'validation_status':'not_validated','causal_status':'not_established'}


def d04_evidence(candidate_id,phenomenon_id,diagnostic):
    if not diagnostic.get('sensitive'):return None
    return {'evidence_id':fingerprint({'anchor':phenomenon_id,'detector':'D04','version':'1.7','candidate':candidate_id}),
            'phenomenon_id':phenomenon_id,'candidate_id':candidate_id,'detector_id':'D04','subtype':'outlier_or_unit_influence',
            'witness_ids':[],'diagnostic':diagnostic,'validation_status':'not_validated','causal_status':'not_established'}
