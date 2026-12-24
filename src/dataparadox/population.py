"""Restricted filter AST execution and physically verified population frames."""

from decimal import Decimal, InvalidOperation
from typing import Any

import polars as pl
from pydantic import ConfigDict, Field
from .contracts import Contract, FilterNode
from .data import DataError, DatasetHandle, ROW_ID
from .identity import fingerprint


def _compare(value, constant, op):
    if value is None:
        return None
    if isinstance(constant, bool):
        if str(value).lower() not in ("true", "false", "0", "1"):
            raise DataError("filter_boolean_type_mismatch")
        value = str(value).lower() in ("true", "1")
    elif type(constant) in (int, float):
        try:
            value, constant = Decimal(str(value)), Decimal(str(constant))
        except InvalidOperation as exc:
            raise DataError("filter_numeric_type_mismatch") from exc
        if not value.is_finite():
            raise DataError("filter_nonfinite_input")
    elif constant is None:
        raise DataError("use_is_null_filter_instead_of_null_comparison")
    else:
        value = str(value)
    if op == "eq": return value == constant
    if op == "ne": return value != constant
    if op == "lt": return value < constant
    if op == "le": return value <= constant
    if op == "gt": return value > constant
    if op == "ge": return value >= constant
    raise DataError("unsupported_filter_operator")


def filter_expression(node: FilterNode, columns: list[str], depth=0) -> pl.Expr:
    if depth > 32:
        raise DataError("filter_depth_exceeded")
    if node.op in ("and", "or", "not"):
        parts = [filter_expression(c, columns, depth + 1) for c in node.children]
        if node.op == "not": return ~parts[0]
        result = parts[0]
        for part in parts[1:]:
            result = result & part if node.op == "and" else result | part
        return result
    if node.column not in columns or node.column == ROW_ID:
        raise DataError("unknown_or_reserved_filter_column")
    column = pl.col(node.column)
    if node.op == "is_null":
        return column.is_null()
    if node.op == "in":
        def matches(value):
            if value is None: return None
            return any(_compare(value, c, "eq") for c in node.value)
        return column.map_elements(matches, return_dtype=pl.Boolean)
    return column.map_elements(lambda v: _compare(v, node.value, node.op), return_dtype=pl.Boolean)


def apply_filters(frame: pl.DataFrame, filters: list[FilterNode]) -> pl.DataFrame:
    if len(filters) > 1000:
        raise DataError("too_many_filters")
    for node in filters:
        frame = frame.lazy().filter(filter_expression(node, frame.columns).fill_null(False)).collect()
    return frame


class PopulationFrame(Contract):
    model_config = ConfigDict(extra="forbid", frozen=True, arbitrary_types_allowed=True)
    frame: pl.DataFrame = Field(exclude=True)
    input_fingerprint: str
    population_fingerprint: str
    rule_fingerprint: str
    population_change_steps: list[dict[str, Any]] = Field(default_factory=list)
    removed_row_count: int = 0
    removed_rows_by_group: dict[str, int] = Field(default_factory=dict)

    @property
    def row_count(self):
        return self.frame.height


def make_frame(dataset: DatasetHandle, frame: pl.DataFrame, rule: Any, *, steps=None,
               removed_row_count=0, removed_rows_by_group=None) -> PopulationFrame:
    if ROW_ID not in frame.columns or frame[ROW_ID].n_unique() != frame.height:
        raise DataError("invalid_population_row_identity")
    # Source-row IDs refer to bytes in this exact source snapshot, including duplicate data rows.
    fp = fingerprint({"input": dataset.input_fingerprint, "source_rows": frame[ROW_ID].sort().to_list()})
    return PopulationFrame(frame=frame, input_fingerprint=dataset.input_fingerprint,
                           population_fingerprint=fp, rule_fingerprint=fingerprint(rule),
                           population_change_steps=steps or [], removed_row_count=removed_row_count,
                           removed_rows_by_group=removed_rows_by_group or {})


def compare_frames(left: PopulationFrame | None, right: PopulationFrame | None) -> str:
    if left is None or right is None:
        return "indeterminate"
    same = (left.input_fingerprint == right.input_fingerprint
            and left.frame[ROW_ID].sort().equals(right.frame[ROW_ID].sort()))
    if same and left.population_fingerprint != right.population_fingerprint:
        raise DataError("population_fingerprint_inconsistency")
    return "same" if same else "changed"


def baseline_frame(dataset: DatasetHandle, filters: list[FilterNode]) -> PopulationFrame:
    return make_frame(dataset, apply_filters(dataset.frame, filters), {"filters": filters})


def reference_frame(dataset, registered, split, policy, comparison_column):
    if split not in registered.frame.columns or split == ROW_ID:
        raise DataError("unknown_or_reserved_split_column")
    missing = registered.frame.filter(pl.col(split).is_null())
    if missing.height and policy == "defer":
        return None, {"reason_code": "missing_split_deferred", "removed_row_count": 0,
                      "missing_row_count": missing.height}
    if not missing.height:
        return registered.model_copy(update={'rule_fingerprint':fingerprint({'reference_split':split,'missing_split_policy':policy})}),{'missing_row_count':0,'removed_row_count':0,'removed_rows_by_group':{}}
    selected = registered.frame.filter(pl.col(split).is_not_null())
    counts = {str(g): int(n) for g, n in missing.group_by(comparison_column).len().iter_rows()}
    changes = [] if not missing.height else [{"operation": "complete_case_split", "column": split,
                                              "removed_rows": missing.height, "approved_as_single_exclusion": False}]
    result = make_frame(dataset, selected, {"reference_split":split, "missing_split_policy":policy},
                        steps=changes, removed_row_count=missing.height, removed_rows_by_group=counts)
    return result, {"missing_row_count": missing.height, "removed_row_count": missing.height,
                    "removed_rows_by_group": counts}


def exclude_whole_category(dataset, reference, split, category):
    mask = pl.col(split).cast(pl.String) == str(category)
    removed = reference.frame.filter(mask)
    if not removed.height:
        raise DataError("excluded_category_does_not_exist")
    remaining = reference.frame.filter(~mask)
    return make_frame(dataset, remaining, {"exclude_whole_stratum": {"column": split, "value": category}},
                      steps=reference.population_change_steps + [{"operation":"exclude_whole_stratum",
                                                                  "column":split, "category":category,
                                                                  "removed_rows":removed.height}],
                      removed_row_count=reference.removed_row_count + removed.height)
