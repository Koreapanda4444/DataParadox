"""Design-aware uncertainty. Arithmetic observations are never promoted by p-values alone."""

from fractions import Fraction
import math
from scipy import stats
from .aggregate import aggregate,comparison
from .numeric import rational


def wilson_interval(x,n,confidence=.95):
    if not 0<=x<=n or n<=0:raise ValueError('invalid_binomial_interval_counts')
    if n>10**12:raise ValueError('sampling_inference_numeric_limit')
    interval=stats.binomtest(int(x),int(n)).proportion_ci(confidence_level=confidence,method='wilson')
    return [float(interval.low),float(interval.high)]


def comparison_uncertainty(frame,metric,*,confidence=.95):
    if not 0<confidence<1:raise ValueError('confidence_must_be_between_zero_and_one')
    base={'validation_status':'not_validated','inference_scope':'descriptive_only','causal_status':'not_established'}
    if metric.entity_id or metric.cluster_id or metric.time_column or metric.sample_weight or metric.grain=='longitudinal':
        return base|{'validation_status':'blocked_missing_design','reason_code':'dependent_or_weighted_design_requires_specialized_protocol'}
    if not metric.independence_confirmed:return base|{'reason_code':'independence_not_confirmed'}
    a,b,delta=comparison(aggregate(frame,metric),metric.comparison_levels)
    if metric.kind=='binomial_rate':
        ia=wilson_interval(int(a.numerator),int(a.denominator),confidence)
        ib=wilson_interval(int(b.numerator),int(b.denominator),confidence)
        pa,pb=float(a.value),float(b.value)
        low=float(delta)-math.sqrt((pa-ia[0])**2+(ib[1]-pb)**2)
        high=float(delta)+math.sqrt((ia[1]-pa)**2+(pb-ib[0])**2)
        return base|{'inference_scope':'sampling_inference','interval_method':'Wilson + Newcombe hybrid difference',
                     'confidence_level':confidence,'group_intervals':{'A':ia,'B':ib},'difference_interval':[max(-1.,low),min(1.,high)],
                     'reason_code':'intervals_are_not_independent_holdout_confirmation'}
    if metric.kind=='arithmetic_mean':
        moments=[]
        for group,value in zip(metric.comparison_levels,(a,b)):
            selected=[r for r in frame.iter_rows(named=True) if str(r[metric.comparison_column])==group]
            if value.denominator<2:return base|{'reason_code':'insufficient_variance_support'}
            if metric.grain=='aggregated':
                if not metric.sum_of_squares:return base|{'reason_code':'aggregated_variance_information_missing'}
                squares=sum((rational(r[metric.sum_of_squares]) for r in selected),Fraction(0))
            else:
                squares=sum((rational(r[metric.value_column])**2*(int(r[metric.frequency_weight]) if metric.frequency_weight else 1) for r in selected),Fraction(0))
            variance=(squares-value.numerator**2/value.denominator)/(value.denominator-1)
            if variance<0:return base|{'reason_code':'inconsistent_sum_of_squares'}
            moments.append((float(variance),int(value.denominator)))
        (va,na),(vb,nb)=moments
        se2=va/na+vb/nb
        if not se2:return base|{'reason_code':'zero_variance_inference_degenerate'}
        df=se2**2/((va/na)**2/(na-1)+(vb/nb)**2/(nb-1))
        margin=float(stats.t.ppf((1+confidence)/2,df))*math.sqrt(se2)
        return base|{'inference_scope':'sampling_inference','interval_method':'Welch t difference',
                     'confidence_level':confidence,'difference_interval':[float(delta)-margin,float(delta)+margin],
                     'degrees_of_freedom':df,'reason_code':'intervals_are_not_independent_holdout_confirmation'}
    return base|{'validation_status':'blocked_missing_design','reason_code':'count_rate_event_process_not_confirmed'}


def adjust_test_family(tests,declared_ids,*,method='holm',predeclared=False):
    if not predeclared:raise ValueError('test_family_must_be_declared_before_selection')
    mapping={test['test_id']:test for test in tests}
    if len(mapping)!=len(tests) or set(mapping)!=set(declared_ids):raise ValueError('test_family_identity_mismatch')
    if method not in ('holm','bh'):raise ValueError('unsupported_multiple_testing_method')
    ids=sorted(mapping);p=[float(mapping[k]['pvalue']) for k in ids]
    if any(not math.isfinite(v) or not 0<=v<=1 for v in p):raise ValueError('invalid_pvalue')
    if method=='bh':adjusted=stats.false_discovery_control(p,method='bh').tolist() if p else []
    else:
        order=sorted(range(len(p)),key=lambda i:p[i]);adjusted=[0.]*len(p);previous=0.
        for rank,index in enumerate(order):
            previous=max(previous,(len(p)-rank)*p[index]);adjusted[index]=min(1.,previous)
    return {'validation_status':'exploratory_adjusted','method':method,'family_size':len(ids),'family_ids':ids,
            'tests':[{'test_id':key,'pvalue':value,'adjusted_pvalue':adj} for key,value,adj in zip(ids,p,adjusted)],
            'selection_warning':'Multiplicity correction does not remove post-selection bias.','causal_status':'not_established'}
