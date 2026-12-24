import pytest
from dataparadox.contracts import ScanPolicy
from dataparadox.manifest import SearchLedger,ManifestError
from dataparadox.planner import Planner
from test_contracts import metric,claim
from test_d01 import simpson


def ledger_for(simpson,**ckw):
    d,f=simpson;p=Planner(d,f,metric(),claim(**ckw),ScanPolicy());ledger=SearchLedger()
    for c in p.candidates():ledger.add(c)
    return ledger,p


def test_retry_counts_unique_candidates_once(simpson):
    l,p=ledger_for(simpson);key=next(iter(l.records))
    l.records[key].update(baseline_frame_comparability='same',candidate_reference_claim_status='baseline_supported_descriptively',claim_comparison_valid=True)
    for state in ['scheduled','attempted','execution_error','scheduled','attempted','no_finding']:l.transition(key,state)
    m=l.snapshot(enumeration_complete=True)
    assert m['execution_attempted_count']==1 and m['evaluation_attempt_total']==2
    assert m['claim_flip_search_status']=='no_flip_within_declared_space'


def test_pending_and_attempt_interruption_have_correct_terminal_status(simpson):
    l,p=ledger_for(simpson,allowed_transformations=['stratify','exclude_whole_stratum'])
    key=next(iter(l.records));l.transition(key,'scheduled');l.transition(key,'attempted')
    m=l.snapshot(enumeration_complete=True)
    assert m['execution_error_count']==1 and m['budget_not_evaluated_count']==2
    assert m['partial_search'] and not m['exhaustive_within_declared_space']


def test_skipped_empty_and_all_ineligible_are_distinct(simpson):
    l=SearchLedger();m=l.snapshot(enumeration_complete=False,universe_defined=False)
    assert m['claim_flip_search_status']=='not_started' and m['universe_size'] is None
    m=SearchLedger().snapshot(enumeration_complete=True)
    assert m['claim_flip_search_status']=='empty_declared_space' and m['universe_size']==0
    l,p=ledger_for(simpson,allowed_split_columns=['absent'])
    assert l.snapshot(enumeration_complete=True)['claim_flip_search_status']=='no_eligible_candidates'


def test_transition_rejects_fabricated_completion(simpson):
    l,p=ledger_for(simpson)
    with pytest.raises(ManifestError):l.transition(next(iter(l.records)),'no_finding')
