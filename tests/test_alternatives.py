from dataparadox.engine import audit
from dataparadox.contracts import ScanPolicy
from test_contracts import metric,claim
from test_d01 import simpson


def test_threshold_boundary_and_near_miss_distance(simpson):
    d,_=simpson
    for threshold,distance,boundary in [('0.05',0,'boundary_not_flipped'),('0.10',.05,'not_flipped')]:
        r=audit(d,metric(),claim(minimum_effect=threshold))
        assert len(r['near_miss']['items'])==2
        assert all(x['distance_to_opposite_threshold']==distance and x['threshold_status']==boundary for x in r['near_miss']['items'])
        assert not r['flip_frontier']['items']
    r=audit(d,metric(),claim())
    assert r['near_miss']['status']=='completed_empty'
    assert len(r['flip_frontier']['items'])==2


def test_minimum_is_family_specific_and_no_duplicate_candidates(simpson):
    d,_=simpson
    r=audit(d,metric(),claim(allowed_transformations=['stratify','exclude_whole_stratum']))
    assert r['manifest']['candidate_count']==3 and r['manifest']['witness_item_count']==4
    ex=[w for w in r['flip_frontier']['items'] if w['transform_family']=='exclude_whole_stratum']
    assert ex[0]['witness_cost']['value']==.35
    assert all(v=='proven_within_declared_space' for v in r['claim_flip_summary']['minimality_status_by_family'].values())


def test_partial_search_never_claims_global_minimum(simpson):
    d,_=simpson
    r=audit(d,metric(),claim(allowed_transformations=['stratify','exclude_whole_stratum']),ScanPolicy(max_candidates_executed=1))
    assert r['manifest']['partial_search']
    assert r['flip_frontier']['frontier_completeness']=='partial'
    assert r['claim_flip_summary']['minimality_status_by_family']['exclude_whole_stratum']=='best_found_in_evaluated_candidates'


def test_pareto_axes_do_not_mix_transformation_units(simpson):
    d,_=simpson
    r=audit(d,metric(),claim(allowed_transformations=['stratify','exclude_whole_stratum']))
    points=r['flip_frontier']['pareto_items']
    assert len(points)==2  # hard subgroup and cheap 35% exclusion dominate within each family.
    assert {p['transform_family'] for p in points}=={'stratify','exclude_whole_stratum'}
    assert not r['flip_frontier']['validation_status_used_as_score']


def test_pareto_retains_tradeoffs_and_removes_only_dominated_points():
    from dataparadox.alternatives import pareto_witnesses
    def w(key,cost,support,effect):
        return {'witness_id':key,'candidate_id':key,'witness_cost':{'value_exact':{'numerator':cost,'denominator':100}},
                'support_A':support,'support_B':support,'contrasted_effect_exact':{'numerator':-effect,'denominator':100}}
    points=[w('cheap',10,90,5),w('strong',30,60,20),w('dominated',40,50,10)]
    assert {p['witness_id'] for p in pareto_witnesses(points,'A_gt_B')}=={'cheap','strong'}
