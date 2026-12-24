"""Derived comparisons reuse evaluated candidates; they never grow search counts."""

from fractions import Fraction
from .identity import fingerprint
from .numeric import exact


def fraction(value):
    return Fraction(value['numerator'],value['denominator'])


def family_complete(artifact, family):
    m=artifact['manifest']
    if not m['candidate_universe_defined'] or not m['enumeration_complete']:return False
    records=[c for c in artifact['candidates'] if c['transform_family']==family]
    return all(c['terminal_status'] in ('finding','no_finding','ineligible')
               and (c['terminal_status']=='ineligible' or c.get('claim_comparison_valid',c.get('baseline_frame_comparability')=='same' and c.get('candidate_reference_claim_status')=='baseline_supported_descriptively')) for c in records)


def witness_order(w):
    return (fraction(w['witness_cost']['value_exact']),-(w['support_A']+w['support_B']),
            -min(w['support_A'],w['support_B']),w['candidate_id'],w.get('stratum_key',w.get('excluded_stratum_key','')))


def derive_alternatives(artifact, top_k=3):
    if artifact['claim_status']!='baseline_supported_descriptively':
        artifact['near_miss']={'status':'not_evaluated','reason_code':'baseline_not_supported','items':[]}
        artifact['flip_frontier']={'status':'not_evaluated','frontier_completeness':'not_evaluated','items':[]}
        return artifact
    families=sorted(artifact['candidate_universe_definition']['allowed_transformations'])
    claim=artifact['claim_spec'];threshold=Fraction(claim['minimum_effect'])
    orientation=1 if claim['relation']=='A_gt_B' else -1
    frontier=[];near=[];minimality={};family_status={}
    candidate_map={c['candidate_id']:c for c in artifact['candidates']}
    for family in families:
        complete=family_complete(artifact,family)
        group=sorted([w for w in artifact['witnesses'] if candidate_map[w['candidate_id']]['transform_family']==family],key=witness_order)
        minimality[family]=('proven_within_declared_space' if complete else 'best_found_in_evaluated_candidates') if group else 'not_applicable_no_flip'
        family_status[family]={'frontier_completeness':'complete_within_declared_space' if complete else 'partial',
                               'evaluated_witness_item_count':len(group),'minimality_status':minimality[family],
                               'declared_space_name':'single_split_column' if family=='stratify' else 'single_whole_category_exclusion'}
        for w in group[:top_k]:
            frontier.append({'candidate_id':w['candidate_id'],'witness_id':w['witness_id'],'transform_family':family,
                             'witness_cost':w['witness_cost'],'support_A':w['support_A'],'support_B':w['support_B'],
                             'contrasted_effect_delta':w['contrasted_effect_delta'],'minimality_status':minimality[family]})
        group_near=[]
        for c in artifact['candidates']:
            if c['transform_family']!=family or c['terminal_status'] not in ('finding','no_finding') or not c.get('claim_comparison_valid'):
                continue
            for contrast in c.get('evaluated_contrasts',[]):
                delta=fraction(contrast['effect_exact'])
                oriented=orientation*delta
                if oriented < -threshold:continue
                distance=max(Fraction(0),oriented+threshold)
                group_near.append({'near_miss_item_id':fingerprint({'candidate':c['candidate_id'],'target':contrast['stratum_key']}),
                                   'candidate_id':c['candidate_id'],'stratum_key':contrast['stratum_key'],'transform_family':family,
                                   'effect_delta':float(delta),'effect_exact':exact(delta),
                                   'distance_to_opposite_threshold':float(distance),'distance_exact':exact(distance),
                                   'threshold_status':'boundary_not_flipped' if distance==0 else 'not_flipped',
                                   'support_A':contrast['support_A'],'support_B':contrast['support_B'],'witness_cost':contrast['witness_cost'],
                                   'near_miss_best_scope':'complete_within_declared_space' if complete else 'evaluated_candidates_only'})
        group_near.sort(key=lambda n:(fraction(n['distance_exact']),-(n['support_A']+n['support_B']),
                                     -min(n['support_A'],n['support_B']),n['candidate_id'],n['stratum_key']))
        near.extend(group_near[:top_k])
    full=all(family_complete(artifact,f) for f in families)
    artifact['claim_flip_summary']['minimality_status_by_family']=minimality
    artifact['flip_frontier']={'status':'representatives' if frontier else 'completed_empty',
                               'frontier_completeness':'complete_within_declared_space' if full else 'partial',
                               'families':family_status,'items':frontier}
    artifact['near_miss']={'status':'completed' if near else 'completed_empty',
                          'near_miss_best_scope':'complete_within_declared_space' if full else 'evaluated_candidates_only','items':near}
    return artifact
