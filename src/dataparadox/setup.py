"""Structural proposals are distinct from user-confirmed metric semantics."""

from .contracts import MetricSpec
from .data import ROW_ID, profile_dataset
from .identity import fingerprint


def propose_metrics(dataset):
    profile = profile_dataset(dataset)
    proposals = []
    for column in profile["columns"]:
        name = column["column"]
        roles = ["comparison_or_split"]
        if column["technical_type"] in ("integer", "numeric"):
            roles += ["value", "possible_count_or_denominator"]
        if column["technical_type"] == "datetime":
            roles += ["time"]
        for role in roles:
            proposals.append({"proposal_id": fingerprint({"input":dataset.input_fingerprint,"column":name,"role":role}),
                              "column":name, "proposed_role":role,
                              "evidence":{"technical_type":column["technical_type"],"unique_nonnull":column["unique_nonnull"]},
                              "required_confirmation":True,
                              "reason_code":"column_structure_does_not_establish_semantics"})
    return {"status":"needs_confirmation", "profile":profile, "proposals":proposals,
            "required_decisions":["kind", "grain", "comparison and ordered levels", "outcome or numerator/denominator",
                                  "unit", "missingness", "frequency/design weights and independence"]}


def confirm_metric(dataset, definition, *, confirmed=False):
    if not confirmed:
        return {"status":"needs_confirmation", "proposed_definition":definition}
    metric = MetricSpec.model_validate(definition | {"semantics_status":"confirmed"})
    columns = [metric.comparison_column] + [getattr(metric, f) for f in (
        "target", "numerator", "denominator", "value_column", "value_sum", "observation_count", "sum_of_squares",
        "count_column", "exposure", "event_count", "exposure_sum", "entity_id", "cluster_id", "time_column",
        "frequency_weight", "sample_weight") if getattr(metric, f)]
    if any(c not in dataset.frame.columns or c == ROW_ID for c in columns):
        raise ValueError("metric refers to missing or reserved columns")
    return metric
