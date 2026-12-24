"""Unique-candidate state transitions and final accounting snapshots."""

from collections import Counter
from .identity import fingerprint
from .planner import TERMINAL


class ManifestError(ValueError):
    pass


class SearchLedger:
    def __init__(self):
        self.records={}
        self.states={}
        self.evaluation_attempt_total=0

    def add(self, candidate):
        key=candidate['candidate_id']
        if key in self.records:
            raise ManifestError('duplicate_candidate_id')
        self.records[key]=candidate
        gate=candidate['gate_status']
        self.states[key]=gate if gate in ('ineligible','deferred') else 'eligible'
        candidate['state_events']=['generated',self.states[key]]

    def transition(self, key, new):
        old=self.states[key]
        allowed={'eligible':{'scheduled','budget_not_evaluated'},'scheduled':{'attempted','budget_not_evaluated'},
                 'attempted':{'finding','no_finding','execution_error'},'execution_error':{'scheduled'}}
        if new not in allowed.get(old,set()):
            raise ManifestError(f'invalid_transition:{old}->{new}')
        self.states[key]=new
        self.records[key]['state_events'].append(new)
        if new=='attempted': self.evaluation_attempt_total+=1
        if new in TERMINAL: self.records[key]['terminal_status']=new

    def finalize(self):
        for key,state in list(self.states.items()):
            if state in ('eligible','scheduled'):
                self.transition(key,'budget_not_evaluated')
                self.records[key]['reason_codes'].append('search_budget_or_cancelled_before_attempt')
            elif state=='attempted':
                self.transition(key,'execution_error')
                self.records[key]['reason_codes'].append('interrupted_during_evaluation')
        if any(v not in TERMINAL for v in self.states.values()):
            raise ManifestError('nonterminal_snapshot')
        return list(self.records.values())

    def snapshot(self, *, enumeration_complete, universe_defined=True, findings=(), evidence=(), witnesses=(),
                 duplicate_suppressed_count=0):
        records=self.finalize()
        counts=Counter(r['terminal_status'] for r in records)
        m={name+'_count':counts[name] for name in TERMINAL}
        m.update(candidate_count=len(records),eligible_count=sum(counts[s] for s in ('finding','no_finding','execution_error','budget_not_evaluated')),
                 executed_count=counts['finding']+counts['no_finding'],
                 execution_attempted_count=counts['finding']+counts['no_finding']+counts['execution_error'],
                 evaluation_attempt_total=self.evaluation_attempt_total,finding_object_count=len(findings),
                 evidence_count=len(evidence),witness_item_count=len(witnesses),duplicate_suppressed_count=duplicate_suppressed_count,
                 candidate_universe_defined=universe_defined,enumeration_complete=enumeration_complete,
                 universe_size=len(records) if enumeration_complete else None,
                 candidate_order_fingerprint=fingerprint([r['candidate_id'] for r in records]),search_policy_version='1.7')
        exhaustive=bool(universe_defined and enumeration_complete and not any(counts[s] for s in ('deferred','budget_not_evaluated','execution_error')))
        m['exhaustive_within_declared_space']=exhaustive
        m['partial_search']=bool(universe_defined and not exhaustive)
        if not universe_defined:
            m.update(search_status='skipped_baseline_not_supported',coverage_attestation_status='not_applicable',
                     partial_search=False,universe_size=None,enumeration_complete=False,exhaustive_within_declared_space=False)
        elif enumeration_complete and not records:
            m.update(search_status='completed_empty_universe',coverage_attestation_status='complete')
        else:
            m.update(search_status='completed' if exhaustive else 'partial',coverage_attestation_status='complete' if exhaustive else 'partial')
        m['unexplored_frontier']='none' if exhaustive else ('not_started' if not universe_defined else 'count_unknown' if not enumeration_complete else 'generated_but_incomplete')
        m['claim_flip_search_status']=claim_flip_status(m,records)
        validate_accounting(m,records)
        return m


def claim_flip_status(m,records):
    if not m['candidate_universe_defined']: return 'not_started'
    if m['enumeration_complete'] and m['candidate_count']==0: return 'empty_declared_space'
    if m['enumeration_complete'] and m['candidate_count']>0 and m['ineligible_count']==m['candidate_count']:
        return 'no_eligible_candidates'
    comparable=all(r.get('claim_comparison_valid',True) and r.get('baseline_frame_comparability','same')=='same'
                   and r.get('candidate_reference_claim_status','baseline_supported_descriptively')=='baseline_supported_descriptively'
                   for r in records if r['terminal_status'] in ('finding','no_finding'))
    full=m['exhaustive_within_declared_space'] and comparable
    if m['witness_item_count']:
        return 'observed_with_full_coverage' if full else 'observed_in_evaluated_candidates'
    if full and m['eligible_count']>0: return 'no_flip_within_declared_space'
    if not comparable: return 'indeterminate'
    if m['executed_count']>0: return 'no_flip_in_evaluated_candidates'
    return 'indeterminate'


def validate_accounting(m,records):
    if m['candidate_count']!=len(records) or len({r['candidate_id'] for r in records})!=len(records):
        raise ManifestError('candidate_count_or_identity_integrity')
    counts=Counter(r['terminal_status'] for r in records)
    if any(r['terminal_status'] not in TERMINAL for r in records): raise ManifestError('nonterminal_snapshot')
    for s in TERMINAL:
        if m[s+'_count']!=counts[s]: raise ManifestError('terminal_counter_mismatch:'+s)
    if m['candidate_count']!=sum(m[s+'_count'] for s in TERMINAL): raise ManifestError('candidate_accounting')
    if m['eligible_count']!=sum(m[s+'_count'] for s in ('budget_not_evaluated','finding','no_finding','execution_error')): raise ManifestError('eligible_accounting')
    if m['executed_count']!=m['finding_count']+m['no_finding_count']: raise ManifestError('execution_accounting')
    if m['execution_attempted_count']!=m['executed_count']+m['execution_error_count']: raise ManifestError('attempt_accounting')
    if m['evaluation_attempt_total']<m['execution_attempted_count']: raise ManifestError('retry_accounting')
    if m['enumeration_complete'] and m['universe_size']!=len(records): raise ManifestError('universe_accounting')
    if m['exhaustive_within_declared_space'] and (not m['enumeration_complete'] or any(m[s+'_count'] for s in ('deferred','budget_not_evaluated','execution_error'))):
        raise ManifestError('false_exhaustiveness')
