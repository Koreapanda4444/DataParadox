"""Exact metric kernel. Fixed-width dataframe sums never touch count totals."""

from collections import Counter
from fractions import Fraction
from typing import Any

import polars as pl
from pydantic import ConfigDict, Field
from .contracts import Contract
from .data import ROW_ID
from .numeric import NumericError, integer, rational, exact
from .population import make_frame


class MetricValue(Contract):
    model_config = ConfigDict(extra="forbid", frozen=True, arbitrary_types_allowed=True)
    numerator: Fraction
    denominator: Fraction
    valid_row_count: int
    kind: str

    @property
    def value(self) -> Fraction:
        if self.denominator <= 0:
            raise NumericError("zero_group_support")
        return self.numerator / self.denominator

    def output(self):
        return {"value":float(self.value),"value_exact":exact(self.value),
                "numerator_exact":exact(self.numerator),"denominator_exact":exact(self.denominator),
                "support":int(self.denominator) if self.denominator.denominator == 1 else float(self.denominator),
                "valid_row_count":self.valid_row_count,"valid_numerator_count":self.valid_row_count,
                "valid_denominator_count":self.valid_row_count}


def _pair(row, metric):
    if metric.kind == "arithmetic_mean":
        if metric.grain == "aggregated":
            if row[metric.value_sum] is None or row[metric.observation_count] is None:return None,"missing_metric_pair"
            x,n = rational(row[metric.value_sum]),integer(row[metric.observation_count])
            if n < 0 or (n == 0 and x != 0):raise NumericError("invalid_aggregate_mean_support")
            if n == 0:return None,"zero_zero_uninformative_row"
        else:
            if row[metric.value_column] is None:return None,"missing_value"
            x,n = rational(row[metric.value_column]),1
    elif metric.kind == "count_rate":
        count_name = metric.event_count if metric.grain == "aggregated" else metric.count_column
        exposure_name = metric.exposure_sum if metric.grain == "aggregated" else metric.exposure
        if row[count_name] is None or row[exposure_name] is None:
            return None, "missing_metric_pair"
        x,n = integer(row[count_name]),rational(row[exposure_name])
        if x < 0 or n < 0 or (n == 0 and x > 0):raise NumericError("invalid_count_exposure")
        if n == 0:return None,"zero_zero_uninformative_row"
    elif metric.kind != "binomial_rate":
        raise NumericError("metric_kind_kernel_not_implemented")
    elif metric.grain == "aggregated":
        raw_x, raw_n = row[metric.numerator], row[metric.denominator]
        if raw_x is None or raw_n is None:
            return None, "missing_metric_pair"
        x, n = integer(raw_x), integer(raw_n)
        if x < 0 or n < 0 or x > n:
            raise NumericError("invalid_binomial_counts")
        if n == 0:
            return None, "zero_zero_uninformative_row"
    else:
        y = row[metric.target]
        if y is None:
            return None, "missing_outcome"
        positive = str(metric.positive_label)
        negative = str(metric.negative_label) if metric.negative_label is not None else ("0" if positive == "1" else "1")
        if str(y) not in (positive, negative):
            raise NumericError("unrecognized_binary_outcome_label")
        x, n = int(str(y) == positive), 1
    if metric.frequency_weight:
        if row[metric.frequency_weight] is None:
            return None, "missing_frequency_weight"
        frequency = integer(row[metric.frequency_weight])
        if frequency < 0:
            raise NumericError("negative_frequency_weight")
        if frequency == 0:
            return None, "zero_frequency_weight"
        x, n = x * frequency, n * frequency
    return (x, n), None


def metric_population(dataset, filtered, metric):
    ids, counts = [], Counter()
    excluded_by_group = Counter()
    excluded_known_support = Counter()
    excluded_unknown_support = Counter()
    for row in filtered.frame.iter_rows(named=True):
        group = row[metric.comparison_column]
        if group is None or str(group) not in metric.comparison_levels:
            counts["missing_or_unselected_comparison_level"] += 1
            continue
        pair, why = _pair(row, metric)
        if why:
            counts[why] += 1
            excluded_by_group[str(group)] += 1
            support_column=(metric.denominator if metric.kind=='binomial_rate' else metric.observation_count if metric.kind=='arithmetic_mean' else metric.exposure_sum) if metric.grain=='aggregated' else (metric.exposure if metric.kind=='count_rate' else None)
            raw_support=row.get(support_column) if support_column else 1
            try:
                support=rational(raw_support) if raw_support is not None else None
                if support is not None and metric.frequency_weight:
                    frequency=row[metric.frequency_weight]
                    support=support*integer(frequency) if frequency is not None else None
            except NumericError:support=None
            if support is None:excluded_unknown_support[str(group)]+=1
            else:excluded_known_support[str(group)]+=support
            if metric.missing_policy == "defer" and why.startswith("missing"):
                raise NumericError("missing_metric_deferred")
        else:
            ids.append(row[ROW_ID])
    selected = filtered.frame if not counts else filtered.frame.filter(pl.col(ROW_ID).is_in(ids))
    steps = filtered.population_change_steps + ([{"operation":"metric_validity","reasons":dict(counts)}] if counts else [])
    result = make_frame(dataset, selected, {"metric":metric,"filtered_rule":filtered.rule_fingerprint},
                        steps=steps, removed_row_count=sum(counts.values()), removed_rows_by_group=dict(excluded_by_group))
    return result, {"total_row_count":filtered.row_count,"valid_row_count":len(ids),
                    "excluded_row_count":sum(counts.values()),"excluded_reasons":dict(counts),
                    "excluded_rows_by_group":dict(excluded_by_group),
                    "excluded_known_support_by_group_exact":{g:exact(Fraction(v)) for g,v in excluded_known_support.items()},
                    "excluded_unknown_support_row_count_by_group":dict(excluded_unknown_support),
                    "null_count":sum(v for k,v in counts.items() if k.startswith("missing"))}


def aggregate(frame: pl.DataFrame, metric, split: str | None = None, *, cancelled=None) -> dict:
    totals = {}
    for index,row in enumerate(frame.iter_rows(named=True)):
        if cancelled and index%4096==0 and cancelled():raise NumericError("cancelled_during_aggregate")
        group = str(row[metric.comparison_column])
        if group not in metric.comparison_levels:
            continue
        category = None if split is None else (None if row[split] is None else str(row[split]))
        key = (category, group)
        pair, why = _pair(row, metric)
        if why:
            raise NumericError("aggregate_requires_valid_metric_population:" + why)
        entry = totals.setdefault(key, [0,0,0])
        entry[0] += pair[0]
        entry[1] += pair[1]
        entry[2] += 1
    result = {key: MetricValue(numerator=Fraction(x),denominator=Fraction(n),valid_row_count=rows,kind=metric.kind)
              for key,(x,n,rows) in totals.items()}
    return result


def comparison(values, levels, category=None):
    a, b = (values.get((category,g)) for g in levels)
    if a is None or b is None:
        raise NumericError("missing_comparison_group")
    return a, b, a.value-b.value


def baseline_claim_status(delta: Fraction | None, claim, *, numerically_indeterminate=False):
    if delta is None:
        return "not_computable"
    if numerically_indeterminate:
        return "numerically_indeterminate_at_baseline"
    threshold = Fraction(claim.minimum_effect)
    oriented = delta if claim.relation == "A_gt_B" else -delta
    if oriented > threshold:
        return "baseline_supported_descriptively"
    if oriented < -threshold:
        return "contradicted_at_baseline"
    return "not_satisfied_at_baseline"


def numerically_indeterminate(delta,metric,threshold="0",scale=1):
    if metric.kind=='binomial_rate':return False
    tolerance=Fraction(metric.numeric_absolute_tolerance)+Fraction(metric.numeric_relative_tolerance)*max(Fraction(1),abs(scale))
    boundaries={Fraction(0),Fraction(threshold),-Fraction(threshold)}
    return any(0<abs(delta-boundary)<=tolerance for boundary in boundaries)
