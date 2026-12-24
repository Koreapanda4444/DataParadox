# DataParadox conclusion audit

PRIVATE LOCAL ANALYSIS · ARTIFACT 1.7

## Summary

| Measure | Result |
| --- | --- |
| claim_status | baseline_supported_descriptively |
| math_findings | 1 |
| finding_objects | 3 |
| witness_items | 4 |
| claim_flip_search_status | observed_with_full_coverage |
| search_status | completed |
| candidate_count | 3 |
| executed_count | 3 |
| validation_status | ['not_validated'] |
| causal_status | not_established |
| private_local_output | True |
| Baseline effect | 0.17916666666666667 |


## Metric & Population

| Property | Value |
| --- | --- |
| kind | binomial_rate |
| grain | aggregated |
| unit | proportion |
| missing_policy | exclude_with_accounting |

Registered, candidate reference and transformed populations are separate. Conditional contrasts preserve the aggregate value.

## Evidence

| Mathematical observation | Claim flip | Validation |
| --- | --- | --- |
| scenario_sign_instability | True | not_validated |
| scenario_sign_instability | True | not_validated |
| strict_simpson_reversal | True | not_validated |

Raw rows and original subgroup labels are omitted. Sparse cells and all related numeric tables are suppressed together.

## Alternatives

| Transformation family | Minimality |
| --- | --- |
| exclude_whole_stratum | proven_within_declared_space |
| stratify | proven_within_declared_space |

Added split columns and removed support fractions have different cost units; costs across families are not combined.

## Search Coverage

| Counter/status | Value |
| --- | --- |
| finding_count | 3 |
| no_finding_count | 0 |
| ineligible_count | 0 |
| deferred_count | 0 |
| budget_not_evaluated_count | 0 |
| execution_error_count | 0 |
| candidate_count | 3 |
| eligible_count | 3 |
| executed_count | 3 |
| execution_attempted_count | 3 |
| evaluation_attempt_total | 3 |
| finding_object_count | 3 |
| evidence_count | 6 |
| witness_item_count | 4 |
| duplicate_suppressed_count | 0 |
| candidate_universe_defined | True |
| enumeration_complete | True |
| universe_size | 3 |
| candidate_order_fingerprint | sha256:b6a4632ee1c1532746b0d7e0b07ae6130e652f57be70ce42014d08dc2c66f1cd |
| search_policy_version | 1.7 |
| exhaustive_within_declared_space | True |
| partial_search | False |
| search_status | completed |
| coverage_attestation_status | complete |
| unexplored_frontier | none |
| claim_flip_search_status | observed_with_full_coverage |


## Validity & Limitations

Descriptive observations and sampling inference are separate. Causality is not established. Independent confirmation has not been granted by this report. D13: Observed rows alone cannot establish or exclude survivor/selection bias. External population and selection information are required. D14: Aggregate relationships cannot establish individual effects. Statistical associations and conditional contrasts do not establish causality.

## Reproduction

Use the canonical private JSON and original input: dataparadox reproduce ARTIFACT --data INPUT. Raw data is not embedded.

## Baseline metrics

| Group | Value | Valid support |
| --- | --- | --- |
| A | 0.7125 | 80 |
| B | 0.5333333333333333 | 120 |


