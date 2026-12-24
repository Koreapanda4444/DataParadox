"""Isolated scaling workers plus independent exact-math and planner-loss measurements."""

import argparse
from fractions import Fraction
import json
import os
from pathlib import Path
import platform
import random
import resource
import subprocess
import sys
import tempfile
import time

from dataparadox.engine import audit,execution_environment
from dataparadox.contracts import MetricSpec,ClaimSpec,ScanPolicy
from dataparadox.artifact import validate_artifact


def contracts():
    metric=MetricSpec(metric_id='rate',grain='aggregated',kind='binomial_rate',numerator='x',denominator='n',
                      comparison_column='group',comparison_levels=['A','B'],unit='proportion')
    claim=ClaimSpec(claim_id='benchmark',metric_id='rate',comparison_levels=['A','B'],relation='A_gt_B',
                    allowed_split_columns=['s'],allowed_transformations=['stratify','exclude_whole_stratum'])
    return metric,claim


def worker(path,cache):
    metric,claim=contracts()
    policy=ScanPolicy(max_candidates_executed=None,time_budget_seconds=None,cache_max_bytes=cache)
    start=time.perf_counter();result=audit(path,metric,claim,policy);elapsed=time.perf_counter()-start
    validate_artifact(result)
    return {'elapsed_seconds':elapsed,'peak_rss_mib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,
            'candidate_count':result['manifest']['candidate_count'],'executed_count':result['manifest']['executed_count'],
            'witness_item_count':len(result['witnesses']),'strict_D01_count':sum(e['detector_id']=='D01' and e['subtype']=='strict_simpson_reversal' for e in result['evidence']),
            'baseline_effect_exact':result['baseline_metrics']['effect_exact'],'cache':result['resource_usage']['aggregate_cache'],
            'exhaustive_within_declared_space':result['manifest']['exhaustive_within_declared_space']}


def oracle_evaluation(folder,cases=200):
    from dataparadox.data import load_dataset
    from dataparadox.aggregate import metric_population
    from dataparadox.population import baseline_frame
    from dataparadox.detectors import evaluate_d01
    randomizer=random.Random(1742);metric,claim=contracts();false_strict=wrong_class=0;strict_cases=0
    for index in range(cases):
        n=[randomizer.randint(1,300) for _ in range(4)];x=[randomizer.randint(0,v) for v in n]
        values=[Fraction(x[i],n[i]) for i in range(4)]
        overall=Fraction(x[0]+x[1],n[0]+n[1])-Fraction(x[2]+x[3],n[2]+n[3])
        deltas=[values[0]-values[2],values[1]-values[3]]
        sign=lambda v:(v>0)-(v<0)
        count=sum(sign(v)==-sign(overall) and sign(overall)!=0 for v in deltas)
        truth='strict_simpson_reversal' if count==2 else 'partial_reversal' if count else 'no_reversal'
        path=Path(folder)/'oracle.csv'
        path.write_text('group,s,x,n\n'+''.join(f'{g},{s},{x[i]},{n[i]}\n' for i,(g,s) in enumerate([('A','e'),('A','h'),('B','e'),('B','h')])))
        d=load_dataset(path);frame,_=metric_population(d,baseline_frame(d,[]),metric)
        actual=evaluate_d01(frame,metric,'s')['math_reversal_status']
        strict_cases+=truth=='strict_simpson_reversal';false_strict+=actual=='strict_simpson_reversal' and truth!='strict_simpson_reversal';wrong_class+=actual!=truth
    path=Path(folder)/'planner.csv';path.write_text('group,s,x,n\nA,e,45,50\nA,h,12,30\nB,e,19,20\nB,h,45,100\n')
    full=audit(path,metric,claim,ScanPolicy(max_candidates_executed=None,time_budget_seconds=None))
    limited=audit(path,metric,claim,ScanPolicy(max_candidates_executed=1,time_budget_seconds=None))
    true={w['candidate_id'] for w in full['witnesses']};observed={w['candidate_id'] for w in limited['witnesses']}
    return {'independent_random_tables':cases,'true_strict_table_count':strict_cases,'false_strict_discovery_count':false_strict,
            'wrong_D01_classification_count':wrong_class,'planner_exhaustive_true_flip_candidate_count':len(true),
            'planner_limited_observed_true_flip_candidate_count':len(observed),'planner_missed_true_flip_candidate_count':len(true-observed),
            'planner_budget_recorded':limited['manifest']['partial_search']}


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--worker');parser.add_argument('--cache',type=int,default=0)
    parser.add_argument('--output',default='benchmarks/scaling_2026-12-24.json');args=parser.parse_args()
    if args.worker:print(json.dumps(worker(args.worker,args.cache)));return
    result={'measurement_date':'2026-12-24','source_head':subprocess.check_output(['git','rev-parse','HEAD']).decode().strip(),
            'environment':execution_environment(),'cpu_count':os.cpu_count(),'platform':platform.platform(),
            'workload':'Repeated four-row synthetic aggregated Simpson table; no empirical population claim.',
            'timing_scope':'Input ingestion through audit; isolated worker peak RSS includes Python/dependency runtime.',
            'memory_limit_enforced':False,'measurements':[],'competitor_benchmarks':'not_benchmarked'}
    with tempfile.TemporaryDirectory(prefix='dataparadox-benchmark-') as folder:
        result['oracle']=oracle_evaluation(folder)
        print('Independent oracle and planner-loss measurement:',result['oracle'],flush=True)
        for count in (100_000,1_000_000):
            path=Path(folder)/f'synthetic_{count}.csv'
            block='A,e,45,50\nA,h,12,30\nB,e,19,20\nB,h,45,100\n'
            with path.open('w') as stream:
                stream.write('group,s,x,n\n')
                for _ in range(count//4):stream.write(block)
            for cache in (0,32*1024*1024):
                output=subprocess.check_output([sys.executable,__file__,'--worker',str(path),'--cache',str(cache)],timeout=900)
                measurement={'physical_rows':count,'input_bytes':path.stat().st_size,'cache_enabled':bool(cache),**json.loads(output)}
                result['measurements'].append(measurement);print(json.dumps(measurement),flush=True)
    Path(args.output).write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print('Saved',args.output,flush=True)


if __name__=='__main__':main()
