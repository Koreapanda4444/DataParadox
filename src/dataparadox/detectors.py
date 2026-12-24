"""Descriptive detector mathematics; inference never alters these observations."""

from fractions import Fraction
from .aggregate import aggregate, comparison, numerically_indeterminate
from .contracts import ScanPolicy
from .identity import fingerprint
from .numeric import NumericError, exact, sign


def analysis_anchor(dataset_fingerprint, metric, registered, candidate, split):
    return fingerprint({"version":"1.7", "input":dataset_fingerprint,"metric":metric,
                        "baseline_population":registered.population_fingerprint,
                        "candidate_population":candidate.population_fingerprint,
                        "split_context":split,"comparison_levels":metric.comparison_levels})


def evaluate_d01(reference, metric, split, policy=None, executor=None):
    policy = policy or ScanPolicy()
    totals = executor.summarize(reference,metric) if executor else aggregate(reference.frame,metric)
    by_split = executor.summarize(reference,metric,split) if executor else aggregate(reference.frame,metric,split)
    a,b,delta = comparison(totals,metric.comparison_levels)
    categories = sorted({key for key,_ in by_split})
    if None in categories or len(categories)<2:
        raise NumericError("not_a_complete_nonmissing_partition")
    subgroups,within,composition = [],Fraction(0),Fraction(0)
    for key in categories:
        sa,sb,subdelta = comparison(by_split,metric.comparison_levels,key)
        if min(sa.denominator,sb.denominator)<policy.min_denominator_for_computation:
            raise NumericError("partition_support_below_computation_minimum")
        if numerically_indeterminate(subdelta,metric,scale=max(abs(sa.value),abs(sb.value))):raise NumericError('numerically_indeterminate_subgroup')
        wa,wb = sa.denominator/a.denominator,sb.denominator/b.denominator
        w = (wa+wb)/2 * subdelta
        c = (wa-wb) * (sa.value+sb.value)/2
        within += w
        composition += c
        subgroups.append({"stratum_key":key,"effect_delta":float(subdelta),"effect_exact":exact(subdelta),
                          "A":sa.output(),"B":sb.output(),"share_A":float(wa),"share_B":float(wb),
                          "share_A_exact":exact(wa),"share_B_exact":exact(wb),
                          "within_contribution":float(w),"within_contribution_exact":exact(w),
                          "composition_contribution":float(c),"composition_contribution_exact":exact(c),
                          "support_warning":min(sa.denominator,sb.denominator)<policy.subgroup_warning_denominator_below})
    if within+composition!=delta:
        raise NumericError("decomposition_integrity_error")
    reversed_groups = sum(sign(Fraction(g["effect_exact"]["numerator"],g["effect_exact"]["denominator"])) == -sign(delta)
                          and sign(delta)!=0 for g in subgroups)
    subtype = "strict_simpson_reversal" if reversed_groups==len(subgroups) else ("partial_reversal" if reversed_groups else "no_reversal")
    if metric.kind == 'arithmetic_mean':
        subtype={'strict_simpson_reversal':'mean_difference_reversal','partial_reversal':'partial_mean_difference_reversal'}.get(subtype,subtype)
    elif metric.kind != 'binomial_rate':subtype='not_applicable_metric_kind'
    return {"math_reversal_status":subtype,"baseline_effect":float(delta),"baseline_effect_exact":exact(delta),
            "baseline_metrics":{"A":a.output(),"B":b.output()},"subgroup_effects":subgroups,
            "contribution":{"within":float(within),"composition":float(composition),
                            "within_exact":exact(within),"composition_exact":exact(composition),
                            "observed_gap_exact":exact(delta),"identity_verified":True},
            "observation_status":"observed_exact","validation_status":"not_validated",
            "inference_scope":"descriptive_only","causal_status":"not_established",
            "comparison_scope_changed":True,"population_changed":False,"estimand_changed":True,
            "interpretation_warnings":["Symmetric arithmetic decomposition is not a causal explanation."]}


def d01_evidence(candidate_id,phenomenon_id,result):
    subtype=result["math_reversal_status"]
    if subtype not in ("strict_simpson_reversal","partial_reversal","mean_difference_reversal","partial_mean_difference_reversal"): return None
    return {"evidence_id":fingerprint({"anchor":phenomenon_id,"detector":"D01","version":"1.7","subtype":subtype,"candidate":candidate_id}),
            "phenomenon_id":phenomenon_id,"candidate_id":candidate_id,"detector_id":"D01", "detector_version":"1.7",
            "subtype":subtype,"witness_ids":[],"observation_status":"observed_exact", "validation_status":"not_validated",
            "causal_status":"not_established","result":result}


def d02_evidence(candidate_id,phenomenon_id,result):
    """Effect variation is descriptive; it is not a heterogeneity significance test."""
    groups=result.get('subgroup_effects',[])
    if not groups:return None
    effects=[Fraction(g['effect_exact']['numerator'],g['effect_exact']['denominator']) for g in groups]
    low,high=min(effects),max(effects)
    if low==high:return None
    subtype='directional_heterogeneity' if low<0<high else 'effect_variation'
    return {'evidence_id':fingerprint({'anchor':phenomenon_id,'detector':'D02','version':'1.7','subtype':subtype,'candidate':candidate_id}),
            'phenomenon_id':phenomenon_id,'candidate_id':candidate_id,'detector_id':'D02','detector_version':'1.7',
            'subtype':subtype,'witness_ids':[],'observation_status':'observed_exact','validation_status':'not_validated',
            'inference_scope':'descriptive_only','causal_status':'not_established',
            'effect_range':{'minimum':float(low),'maximum':float(high),'minimum_exact':exact(low),'maximum_exact':exact(high)},
            'interpretation_warnings':['Effect variation is not proof of statistically significant heterogeneity.']}


def compare_d03_estimands(result, reference_weights=None):
    groups=result['subgroup_effects']
    if not groups:raise NumericError('standardization_requires_common_strata')
    pooled={g:Fraction(result['baseline_metrics'][g]['value_exact']['numerator'],result['baseline_metrics'][g]['value_exact']['denominator']) for g in ('A','B')}
    uniform={g:sum((Fraction(row[g]['value_exact']['numerator'],row[g]['value_exact']['denominator']) for row in groups),Fraction(0))/len(groups) for g in ('A','B')}
    output={'pooled':{g:float(v) for g,v in pooled.items()},'unweighted_stratum_mean':{g:float(v) for g,v in uniform.items()},
            'pooled_delta_exact':exact(pooled['A']-pooled['B']),'unweighted_delta_exact':exact(uniform['A']-uniform['B']),
            'estimand_changed':True,'causal_status':'not_established','standardized':None}
    if reference_weights is not None:
        from .numeric import rational
        weights={str(k):rational(v) for k,v in reference_weights.items()}
        if set(weights)!={row['stratum_key'] for row in groups} or any(v<0 for v in weights.values()) or sum(weights.values())!=1:
            raise NumericError('reference_weights_require_exact_nonnegative_common_distribution')
        values={g:sum((weights[row['stratum_key']]*Fraction(row[g]['value_exact']['numerator'],row[g]['value_exact']['denominator']) for row in groups),Fraction(0)) for g in ('A','B')}
        output['standardized']={'values':{g:float(v) for g,v in values.items()},'effect_exact':exact(values['A']-values['B']),
                                'reference_weights':reference_weights,'interpretation':'Declared technical sensitivity distribution; not a unique true rate.'}
    return output


def d03_evidence(candidate_id,phenomenon_id,result,weights=None):
    comparison=compare_d03_estimands(result,weights)
    result['estimand_comparison']=comparison
    pooled=Fraction(**comparison['pooled_delta_exact'])
    alternatives=[Fraction(**comparison['unweighted_delta_exact'])]
    if comparison['standardized']:alternatives.append(Fraction(**comparison['standardized']['effect_exact']))
    if not any(sign(v)!=sign(pooled) for v in alternatives):return None
    return {'evidence_id':fingerprint({'anchor':phenomenon_id,'detector':'D03','version':'1.7','candidate':candidate_id,'weights':weights}),
            'phenomenon_id':phenomenon_id,'candidate_id':candidate_id,'detector_id':'D03','detector_version':'1.7',
            'subtype':'estimand_changed','witness_ids':[],'validation_status':'not_validated','observation_status':'observed_exact',
            'causal_status':'not_established','estimand_comparison':comparison}
