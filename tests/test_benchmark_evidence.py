import json
from pathlib import Path


def test_recorded_scaling_and_oracle_evidence_is_complete():
    r=json.loads((Path(__file__).parents[1]/'benchmarks/scaling_2026-12-24.json').read_text())
    assert {(m['physical_rows'],m['cache_enabled']) for m in r['measurements']}=={(100000,False),(100000,True),(1000000,False),(1000000,True)}
    assert r['oracle']['false_strict_discovery_count']==0 and r['oracle']['wrong_D01_classification_count']==0
    assert r['oracle']['planner_missed_true_flip_candidate_count']==2 and r['oracle']['planner_budget_recorded']
    assert all(m['baseline_effect_exact']=={'numerator':43,'denominator':240} and m['exhaustive_within_declared_space'] for m in r['measurements'])
    assert r['competitor_benchmarks']=='not_benchmarked'
