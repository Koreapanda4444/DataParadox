"""Capability and partition gates separate arithmetic from inference support."""

import polars as pl
from .contracts import Contract, ScanPolicy
from .data import ROW_ID, profile_dataset
from .numeric import integer, rational


class GateResult(Contract):
    status: str
    reason_codes: list[str]
    required_fields: list[str]
    warnings: list[str]
    calculation_support: str = "supported"
    direction_support: str = "supported"
    inference_support: str = "not_validated"


def required_columns(metric):
    specific={('binomial_rate',True):['numerator','denominator'],('binomial_rate',False):['target'],
              ('arithmetic_mean',True):['value_sum','observation_count','sum_of_squares'],('arithmetic_mean',False):['value_column'],
              ('count_rate',True):['event_count','exposure_sum'],('count_rate',False):['count_column','exposure']}[(metric.kind,metric.grain=='aggregated')]
    names=['comparison_column','entity_id','cluster_id','time_column','frequency_weight','sample_weight']+specific
    return [getattr(metric,n) for n in names if getattr(metric,n)]


def metric_gate(dataset, metric):
    missing = [c for c in required_columns(metric) if c not in dataset.frame.columns or c == ROW_ID]
    if missing:
        return GateResult(status="ineligible", reason_codes=["missing_metric_columns"], required_fields=missing,
                          warnings=[], calculation_support="blocked",direction_support="blocked")
    if metric.semantics_status != "confirmed":
        return GateResult(status="deferred",reason_codes=["metric_semantics_need_confirmation"],required_fields=[],warnings=[])
    if metric.sample_weight:
        return GateResult(status="deferred",reason_codes=["design_weight_calculation_not_supported"],required_fields=["sampling_design"],
                          warnings=[],calculation_support="blocked",direction_support="blocked",inference_support="blocked_missing_design")
    if metric.kind == "binomial_rate" and metric.grain != "aggregated":
        if metric.negative_label is None and str(metric.positive_label) not in ("0", "1"):
            return GateResult(status="deferred",reason_codes=["negative_outcome_label_needs_confirmation"],required_fields=["negative_label"],warnings=[])
    warnings = ["causal_status_not_established", "survivor_population_not_observed"]
    inference = "not_validated"
    if metric.entity_id or metric.cluster_id or metric.time_column or metric.grain == "longitudinal":
        warnings.append("dependent_observations_require_validation_design")
        inference = "blocked_missing_design"
    elif not metric.independence_confirmed:
        warnings.append("independence_not_confirmed")
    return GateResult(status="eligible",reason_codes=[],required_fields=[],warnings=warnings,inference_support=inference)


def partition_diagnostics(dataset, frame, metric, split, missing_split_policy="defer", policy=None):
    policy = policy or ScanPolicy()
    if split == metric.comparison_column:
        return {"status":"ineligible","eligibility_reason_codes":["split_is_comparison_column"],"per_level_support":[]}
    if split not in frame.columns or split == ROW_ID:
        return {"status":"ineligible","eligibility_reason_codes":["missing_or_reserved_split"],"per_level_support":[]}
    grouped=frame.select([metric.comparison_column,split]).group_by([metric.comparison_column,split]).len()
    counts={(str(g),str(s)):int(n) for g,s,n in grouped.iter_rows() if s is not None}
    categories=sorted({s for g,s in counts})
    missing=frame[split].null_count()
    reasons, warnings = [], []
    status = "eligible"
    if len(categories) < 2:
        status, reasons = "ineligible", ["partition_needs_multiple_categories"]
    if len(categories) > policy.max_categories_per_split:
        status, reasons = "ineligible", ["category_limit_exceeded"]
    if split in required_columns(metric):
        status, reasons = "ineligible", ["split_is_metric_or_observation_identifier"]
    if missing and missing_split_policy == "defer":
        status, reasons = "deferred", ["missing_split_deferred"]
    if any(word in split.lower() for word in ("future", "post_outcome", "after_result")):
        warnings.append("possible_future_or_post_outcome_information_requires_review")
        if status == "eligible":
            status, reasons = "deferred", ["partition_semantics_need_confirmation"]
    per_level = []
    for category in categories:
        item = {"stratum_key":category,"rows_by_group":{}}
        for group in metric.comparison_levels:
            n = counts.get((group,category),0)
            item["rows_by_group"][group] = n
            if not n and status == "eligible":
                status, reasons = "ineligible", ["missing_comparison_level_in_partition"]
        per_level.append(item)
    return {"status":status,"eligibility_reason_codes":reasons,"partition_semantics_status":"explicitly_requested_requires_domain_review",
            "overlap_status":"single_column_partition","missing_split_accounting":{"missing_rows":missing},
            "per_level_support":per_level,"support_warning":warnings,
            "interpretation_note":"Partition structure does not establish scientific appropriateness."}


def capability_matrix():
    return [{"kind":kind,"grain":grain,"required_fields":fields,
             "calculation_support":"supported_when_confirmed", "direction_support":"supported_with_numeric_policy",
             "inference_support":"requires_independence_and_design", "blocking_reasons":["missing_contract_or_design"]}
            for kind,grain,fields in [
                ("binomial_rate","individual",["target","positive_label"]),
                ("binomial_rate","aggregated",["numerator","denominator"]),
                ("arithmetic_mean","individual",["value_column"]),
                ("arithmetic_mean","aggregated",["value_sum","observation_count"]),
                ("count_rate","event",["count_column","exposure","exposure_unit","observation_period"]),
                ("count_rate","aggregated",["event_count","exposure_sum","exposure_unit","observation_period"])]]
