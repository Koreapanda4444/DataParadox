"""Confirmed analysis contracts. No data semantics are inferred here."""

from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from typing import Any, Literal, Self
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, validate_default=True)


class FilterNode(Contract):
    op: Literal["eq", "ne", "lt", "le", "gt", "ge", "in", "is_null", "and", "or", "not"]
    column: str | None = None
    value: Any = None
    children: list["FilterNode"] = Field(default_factory=list)

    @model_validator(mode="after")
    def shape(self) -> Self:
        if self.op in ("and", "or", "not"):
            if self.column is not None or self.value is not None:
                raise ValueError("logical filters accept only children")
            if not self.children or (self.op == "not" and len(self.children) != 1):
                raise ValueError("invalid logical filter arity")
        else:
            if not self.column or self.children:
                raise ValueError("comparison filter needs a column and no children")
            values = self.value if self.op == "in" else [self.value]
            if not isinstance(values, list) or any(type(v) not in (str, int, float, bool, type(None)) for v in values):
                raise ValueError("filter constants must be JSON scalars")
            if any(isinstance(v, float) and not Decimal(str(v)).is_finite() for v in values):
                raise ValueError("nonfinite filter constant")
        return self


class MetricSpec(Contract):
    metric_id: str = Field(min_length=1)
    grain: Literal["individual", "event", "aggregated", "longitudinal"]
    kind: Literal["binomial_rate", "arithmetic_mean", "count_rate"]
    comparison_column: str = Field(min_length=1)
    comparison_levels: list[str] = Field(min_length=2, max_length=2)
    unit: str = Field(min_length=1)
    semantics_status: Literal["structural", "proposed", "confirmed"] = "confirmed"
    missing_policy: Literal["exclude_with_accounting", "defer"] = "exclude_with_accounting"
    target: str | None = None
    positive_label: str | int | bool | None = None
    negative_label: str | int | bool | None = None
    numerator: str | None = None
    denominator: str | None = None
    value_column: str | None = None
    value_sum: str | None = None
    observation_count: str | None = None
    sum_of_squares: str | None = None
    count_column: str | None = None
    exposure: str | None = None
    event_count: str | None = None
    exposure_sum: str | None = None
    exposure_unit: str | None = None
    observation_period: str | None = None
    entity_id: str | None = None
    cluster_id: str | None = None
    time_column: str | None = None
    frequency_weight: str | None = None
    sample_weight: str | None = None
    independence_confirmed: bool = False
    numeric_absolute_tolerance: str = "0.000000000001"
    numeric_relative_tolerance: str = "0.000000000001"

    @model_validator(mode="after")
    def fields_for_kind(self) -> Self:
        if len(set(self.comparison_levels)) != 2:
            raise ValueError("comparison levels must be distinct and ordered")
        required = {
            ("binomial_rate", True): ("numerator", "denominator"),
            ("binomial_rate", False): ("target",),
            ("arithmetic_mean", True): ("value_sum", "observation_count"),
            ("arithmetic_mean", False): ("value_column",),
            ("count_rate", True): ("event_count", "exposure_sum", "exposure_unit", "observation_period"),
            ("count_rate", False): ("count_column", "exposure", "exposure_unit", "observation_period"),
        }[(self.kind, self.grain == "aggregated")]
        missing = [name for name in required if not getattr(self, name)]
        if missing:
            raise ValueError("missing metric fields: " + ", ".join(missing))
        if self.kind == "binomial_rate" and self.grain != "aggregated" and self.positive_label is None:
            raise ValueError("positive_label must be explicit (including neutral 1)")
        if self.positive_label is not None and self.negative_label == self.positive_label:
            raise ValueError("outcome labels must be distinct")
        for name in ("numeric_absolute_tolerance", "numeric_relative_tolerance"):
            d = Decimal(getattr(self, name))
            if not d.is_finite() or d < 0:
                raise ValueError("numeric tolerances must be finite and nonnegative")
        if self.sample_weight and self.frequency_weight:
            raise ValueError("design weights and frequency weights cannot be mixed")
        return self


def decimal_string(value: Any) -> str:
    if isinstance(value, bool):
        raise ValueError("boolean is not an effect threshold")
    try:
        d = Decimal(str(value))
    except InvalidOperation as exc:
        raise ValueError("expected a decimal threshold") from exc
    if not d.is_finite() or d < 0:
        raise ValueError("effect threshold must be finite and nonnegative")
    text = format(d, "f")
    return text.rstrip("0").rstrip(".") if "." in text else text


class ClaimSpec(Contract):
    claim_id: str = Field(min_length=1)
    metric_id: str = Field(min_length=1)
    comparison_levels: list[str] = Field(min_length=2, max_length=2)
    baseline_population_filters: list[FilterNode] = Field(default_factory=list)
    relation: Literal["A_gt_B", "A_lt_B"]
    minimum_effect: str = "0"
    allowed_transformations: list[Literal["stratify", "exclude_whole_stratum"]] = Field(default_factory=lambda: ["stratify"])
    allowed_split_columns: list[str] = Field(default_factory=list)
    missing_split_policy: Literal["defer", "complete_case_with_accounting"] = "defer"
    support_policy: Literal["default"] = "default"
    search_profile: Literal["auto_default", "exhaustive_small"] = "exhaustive_small"
    holdout_validation: Literal["exploratory_only", "registered_holdout"] = "exploratory_only"

    @field_validator("minimum_effect", mode="before")
    @classmethod
    def threshold(cls, value):
        return decimal_string(value)

    @model_validator(mode="after")
    def distinct_levels(self) -> Self:
        if len(set(self.comparison_levels)) != 2:
            raise ValueError("comparison levels must be distinct")
        return self

    def check_metric(self, metric: MetricSpec) -> None:
        if metric.metric_id != self.metric_id or metric.comparison_levels != self.comparison_levels:
            raise ValueError("claim metric and ordered comparison levels must match MetricSpec")


class ClaimRegistration(Contract):
    claim_registration_id: str = Field(default_factory=lambda: str(uuid4()))
    claim_registered_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    claim_fingerprint: str


class ScanPolicy(Contract):
    max_split_depth: Literal[1] = 1
    max_categories_per_split: int = Field(default=8, ge=2)
    max_candidates_executed: int | None = Field(default=1000, ge=0)
    time_budget_seconds: float | None = Field(default=60, ge=0, allow_inf_nan=False)
    max_candidates_generated: int | None = Field(default=None, ge=0)
    min_denominator_for_computation: int = Field(default=1, ge=1)
    subgroup_warning_denominator_below: int = Field(default=30, ge=1)
    top_k_per_family: int = Field(default=3, ge=1)
    standardization_reference_weights: dict[str, str] | None = None
    random_seed: int = 0
    memory_budget_bytes: int | None = Field(default=None,ge=1)
    cache_max_bytes: int = Field(default=32 * 1024 * 1024, ge=0)
    policy_version: Literal["1.7"] = "1.7"
