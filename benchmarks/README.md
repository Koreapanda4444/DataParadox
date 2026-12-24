# Scaling and independent correctness measurements

Measured 2026-12-24. Source HEAD: `4390382f52dc8cd02ef2f2b978dd294a0a8050dc`. One isolated run per configuration.

| Physical rows | Cache | Wall time (s) | Worker peak RSS (MiB) | Aggregate misses / hits | Executed candidates |
| ---: | --- | ---: | ---: | ---: | ---: |
| 100,000 | off | 4.459 | 145.96 | 11 / 0 | 3 |
| 100,000 | on | 2.277 | 151.89 | 4 / 7 | 3 |
| 1,000,000 | off | 48.148 | 238.14 | 11 / 0 | 3 |
| 1,000,000 | on | 20.707 | 245.11 | 4 / 7 | 3 |

The fixture repeats the four-row aggregated Simpson example. Input bytes are approximately 1.03 MB and 10.25 MB. All configurations exactly preserve 43/240, D01 strict count 1, candidate count 3 and Claim Witness count 4. The measurement includes ingestion through audit; peak RSS includes the worker runtime. It does not establish a universal throughput or memory guarantee.

The independent oracle uses standard-library Fraction arithmetic on 200 seeded random tables: 5 true strict cases, 0 false strict discoveries and 0 wrong D01 classifications. A separate budget experiment finds 1 of 3 true flip candidates and records 2 missed candidates as partial search. Detection errors and search omissions are separate metrics.

Cache-on results perform 4 aggregate computations with 7 hits versus 11 uncached computations. The cache stores about 6.6 KiB for this low-cardinality workload. Results for wide tables/high cardinality/large scenario sets need separate measurements.

The starting policies of 8 categories, 1,000 candidate attempts and 60 seconds remain configurable. A denominator below 30 is a warning policy, not a statistical guarantee. These measurements exercise 3 candidates and do not validate the full default budget across all workloads.

Reproduce: `python scripts/benchmark.py`. Each size/cache combination runs in a fresh subprocess. No competitor was executed; competitive benchmark status is `not_benchmarked`.
