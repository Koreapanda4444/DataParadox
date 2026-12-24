"""Scenario envelopes describe only the declared and actually evaluated choices."""

from fractions import Fraction
from .numeric import sign


def derive_robustness(artifact, *, post_hoc_scenarios=False):
    baseline=artifact.get('baseline_metrics')
    if baseline is None:
        return {'status':'not_evaluated','reason_code':'baseline_not_computable','families':{}}
    base=Fraction(**baseline['effect_exact'])
    families={}
    for family in artifact['candidate_universe_definition']['allowed_transformations']:
        candidates=[c for c in artifact['candidates'] if c['transform_family']==family]
        effects=[];retained=flipped=tied=indeterminate=0
        evaluated_candidates=0
        for c in candidates:
            if c['terminal_status'] not in ('finding','no_finding'):continue
            evaluated_candidates+=1
            if c.get('baseline_frame_comparability')!='same':
                indeterminate+=1;continue
            result=c.get('result',{})
            values=([Fraction(**g['effect_exact']) for g in result.get('subgroup_effects',[])] if family=='stratify'
                    else [Fraction(**result['contrasted_effect_exact'])] if 'contrasted_effect_exact' in result else [])
            for delta in values:
                effects.append(delta)
                if sign(delta)==0:tied+=1
                elif sign(delta)==sign(base):retained+=1
                else:flipped+=1
        families[family]={'eligible_candidate_count':sum(c['gate_status']=='eligible' for c in candidates),
                          'evaluated_candidate_count':evaluated_candidates,'evaluated_scenario_count':len(effects)+indeterminate,
                          'retained':retained,'flipped':flipped,'tied':tied,'indeterminate':indeterminate,
                          'effect_interval':[float(min(effects)),float(max(effects))] if effects else None,
                          'coverage_scope':'declared_space' if artifact['manifest']['exhaustive_within_declared_space'] else 'evaluated_candidates_only'}
    return {'status':'evaluated','reference_effect':float(base),'families':families,
            'post_hoc_scenarios':post_hoc_scenarios,'validation_status':'not_validated','causal_status':'not_established',
            'uncertainty_note':'Counts summarize tested settings, not reversal probabilities or population confidence.'}


def ranking_stability(baseline,scenarios,*,post_hoc=False):
    """Explicit comparable-entity rank scenarios; no automatic rank ClaimSpec."""
    keys=set(baseline)
    def order(values):return sorted(values,key=lambda k:(-values[k],str(k)))
    reference=order(baseline);results=[]
    for label,values in scenarios.items():
        if set(values)!=keys:
            results.append({'scenario':label,'status':'not_comparable','reason_code':'entity_population_changed'})
            continue
        ranking=order(values)
        results.append({'scenario':label,'status':'evaluated','ranking':ranking,'retained':ranking==reference,
                        'ties':len(set(values.values()))!=len(values)})
    return {'reference_ranking':reference,'scenarios':results,'post_hoc_scenarios':post_hoc,
            'validation_status':'not_validated','causal_status':'not_established'}
