"""Deterministic finite, authorized single-column candidate universe."""

from typing import Literal
from pydantic import Field
from .contracts import Contract
from .eligibility import partition_diagnostics
from .identity import candidate_identity, claim_fingerprint, fingerprint

TERMINAL = ("finding","no_finding","ineligible","deferred","budget_not_evaluated","execution_error")


class CandidateRecord(Contract):
    candidate_id: str
    terminal_status: Literal["finding","no_finding","ineligible","deferred","budget_not_evaluated","execution_error"] = "budget_not_evaluated"
    transform_family: Literal["stratify","exclude_whole_stratum"]
    split_columns: list[str]
    transform_parameters: dict = Field(default_factory=dict)
    planned_frame_rules: dict
    resolution_status: Literal["resolved","not_resolved"] = "not_resolved"
    resolved_analysis_fingerprint: str | None = None
    candidate_reference_claim_status: str | None = None
    math_reversal_status: str | None = None
    claim_flip_observed: bool | Literal["not_evaluated"] = "not_evaluated"
    phenomenon_id: str | None = None
    evidence_ids: list[str] = Field(default_factory=list)
    witness_ids: list[str] = Field(default_factory=list)
    reason_codes: list[str] = Field(default_factory=list)
    gate_status: str = "eligible"
    partition_diagnostics: dict = Field(default_factory=dict)


class Planner:
    def __init__(self, dataset, registered, metric, claim, policy):
        claim.check_metric(metric)
        self.dataset,self.registered,self.metric,self.claim,self.policy=dataset,registered,metric,claim,policy
        self.duplicate_suppressed_count=0
        self.enumeration_complete=False
        self.generated_ids=[]
        self.column_diagnostics={}
        self.definition={"version":"1.7","input_fingerprint":dataset.input_fingerprint,
                         "metric_fingerprint":fingerprint(metric),"claim_fingerprint":claim_fingerprint(claim,metric),
                         "comparison_levels":metric.comparison_levels,"split_columns":sorted(set(claim.allowed_split_columns)),
                         "allowed_transformations":{f:({"max_added_split_columns":1,"require_complete_partition":True} if f=="stratify"
                                                         else {"excluded_category_count":1,"require_whole_category":True})
                                                    for f in sorted(set(claim.allowed_transformations))},
                         "registered_baseline_rule_fingerprint":fingerprint({"filters":claim.baseline_population_filters,"metric":metric}),
                         "candidate_reference_rule":"apply_confirmed_split_missing_policy",
                         "transformed_frame_rule":"apply_authorized_transformation_only",
                         "missing_split_policy":claim.missing_split_policy,"support_policy":claim.support_policy,
                         "category_limit_per_split":policy.max_categories_per_split,"candidate_order":"canonical_lexicographic",
                         "candidate_canonicalization_version":"1.7","eligibility_policy_version":"1.7","cost_contract_version":"1.7"}

    def candidates(self):
        seen=set()
        for split in sorted(self.claim.allowed_split_columns):
            if split not in self.column_diagnostics:self.column_diagnostics[split]=partition_diagnostics(
                self.dataset,self.registered.frame,self.metric,split,self.claim.missing_split_policy,self.policy)
            diagnostics=self.column_diagnostics[split]
            categories=(sorted({str(v) for v in self.registered.frame[split].drop_nulls().unique().to_list()})
                        if split in self.registered.frame.columns else [])
            for family in sorted(self.claim.allowed_transformations):
                params=[{}] if family=="stratify" else [{"excluded_stratum_key":v} for v in categories]
                for parameters in params:
                    identifier,rules=candidate_identity(self.dataset.input_fingerprint,self.metric,self.claim,split,family,parameters,self.policy)
                    if identifier in seen:
                        self.duplicate_suppressed_count+=1
                        continue
                    seen.add(identifier)
                    status=diagnostics["status"]
                    candidate=CandidateRecord(candidate_id=identifier,transform_family=family,split_columns=[split],
                                              transform_parameters=parameters,planned_frame_rules=rules,gate_status=status,
                                              terminal_status=status if status in ("ineligible","deferred") else "budget_not_evaluated",
                                              reason_codes=diagnostics["eligibility_reason_codes"],partition_diagnostics=diagnostics)
                    self.generated_ids.append(identifier)
                    yield candidate.model_dump()
        self.enumeration_complete=True
