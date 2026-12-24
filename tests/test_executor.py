from dataparadox.executor import AggregateExecutor
from dataparadox.engine import audit
from dataparadox.contracts import ScanPolicy
from dataparadox.reproduction import comparable_result
from test_contracts import metric,claim
from test_d01 import simpson


def test_cache_is_bounded_and_semantic_contracts_are_isolated(simpson):
    d,f=simpson;executor=AggregateExecutor(4096)
    first=executor.summarize(f,metric());second=executor.summarize(f,metric())
    assert first==second and executor.hits==1 and executor.bytes<=4096
    executor.summarize(f,metric(positive_label='declared-not-used'))
    assert executor.misses==2


def test_cache_toggle_preserves_calculation_and_cancel_snapshot(simpson):
    d,_=simpson;c=claim(allowed_transformations=['stratify','exclude_whole_stratum'])
    a=audit(d,metric(),c,ScanPolicy(cache_max_bytes=0));b=audit(d,metric(),c)
    assert comparable_result(a)==comparable_result(b)
    assert b['resource_usage']['aggregate_cache']['hits']>0
    early=audit(d,metric(),c,cancelled=lambda:True)
    assert early['manifest']['search_status']=='skipped_baseline_not_supported' and 'cancelled_during_aggregate' in early['reason_codes']
    calls=0
    def stop_after_baseline():
        nonlocal calls
        calls+=1
        return calls>=3
    cancelled=audit(d,metric(),c,cancelled=stop_after_baseline)
    assert cancelled['manifest']['partial_search'] and not cancelled['manifest']['exhaustive_within_declared_space']
    assert all(c['terminal_status'] in ('execution_error','budget_not_evaluated') for c in cancelled['candidates'])


def test_memory_soft_gate_is_honest(simpson):
    d,_=simpson;r=audit(d,metric(),claim(),ScanPolicy(memory_budget_bytes=1))
    assert 'estimated_dataframe_memory_budget_exceeded' in r['reason_codes'] and not r['witnesses']
    assert 'not_process_rss' in r['resource_usage']['memory_limit_scope']
