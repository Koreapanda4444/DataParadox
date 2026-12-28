"""IPC-only data preparation contracts; no GUI or spreadsheet dependency."""
from typing import Literal
from pydantic import Field, model_validator
from dataparadox.contracts import Contract, MetricSpec, FilterNode
from .protocol_source import SourceReference


class WorkbookInspectPayload(Contract):
    source_path: str


class WorkbookSelection(WorkbookInspectPayload):
    input_fingerprint: str = Field(pattern=r"^sha256:[a-f0-9]{64}$")
    sheet: str = Field(min_length=1, max_length=100)
    header_row: int = Field(default=1, ge=1, le=1048576)
    first_column: int = Field(default=1, ge=1, le=16384)
    last_column: int | None = Field(default=None, ge=1, le=16384)
    first_data_row: int | None = Field(default=None, ge=1, le=1048576)
    preview_column_offset: int = Field(default=0, ge=0, le=255)
    last_row: int | None = Field(default=None, ge=1, le=1048576)
    column_names: dict[str,str] = Field(default_factory=dict, max_length=256)
    column_types: dict[str,Literal["string","integer","float","boolean","date"]] = Field(default_factory=dict, max_length=256)
    null_values: list[str] = Field(default_factory=list, max_length=64)
    skip_empty_rows: bool = True
    preview_rows: int = Field(default=50, ge=1, le=200)

    @model_validator(mode="after")
    def range_valid(self):
        if self.last_column is not None and not 0 <= self.last_column-self.first_column < 256:
            raise ValueError("selected_column_budget")
        if self.first_data_row is not None and self.first_data_row <= self.header_row:raise ValueError("invalid_data_start_row")
        if self.last_row is not None and self.last_row < (self.first_data_row or self.header_row):
            raise ValueError("invalid_selected_rows")
        if any(not value.strip() or len(value)>256 for value in self.column_names.values()):
            raise ValueError("invalid_column_mapping")
        return self


class WorkbookCommitPayload(WorkbookSelection):
    approved: Literal[True]
    preview_fingerprint: str = Field(pattern=r"^sha256:[a-f0-9]{64}$")
    expected_active_version: str | None = None


class RecipeStep(Contract):
    operation: Literal["trim","nulls","cast","drop","filter"]
    enabled: bool = True
    columns: list[str] = Field(default_factory=list, max_length=256)
    values: list[str] = Field(default_factory=list, max_length=64)
    target_type: Literal["string","integer","float","boolean","date"] | None = None
    errors: Literal["abort","null"] = "abort"
    condition: FilterNode | None = None


class PreparationPayload(Contract):
    source: SourceReference
    recipe: list[RecipeStep] = Field(max_length=64)
    approved: bool = False
    input_version_id: str | None = None
    expected_active_version: str | None = None
    preview_fingerprint: str | None = Field(default=None,pattern=r"^sha256:[a-f0-9]{64}$")


class QualityPayload(Contract):
    source: SourceReference
    sample_limit: int | None = Field(default=10000, ge=1, le=100000)
    metric: MetricSpec | None = None


PAYLOADS = {"excel_inspect":WorkbookInspectPayload,"excel_preview":WorkbookSelection,
    "excel_commit":WorkbookCommitPayload,"quality":QualityPayload,
    "prep_preview":PreparationPayload,"prep_commit":PreparationPayload}
