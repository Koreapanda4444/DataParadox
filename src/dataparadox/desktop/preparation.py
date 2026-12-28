"""Data preparation dispatcher. Backends are enabled as each unit is verified."""
ERROR_CODES=frozenset({"preparation_unavailable","preparation_cancelled","workbook_unsupported_format",
    "workbook_corrupt_or_encrypted","workbook_budget_exceeded","workbook_source_changed",
    "workbook_formulas_blocked","workbook_header_mapping_required","workbook_sheet_not_found",
    "workbook_external_links","workbook_type_conversion_failed","input_approval_required",
    "input_lineage_blocked","input_version_conflict","recipe_invalid","recipe_conversion_failed"})


class PreparationError(ValueError):
    def __init__(self,code):
        if code not in ERROR_CODES:raise ValueError("unknown_preparation_error")
        self.code=code;super().__init__(code)


def execute_preparation(request, *, cancelled=None, progress=None):
    if request.action=="excel_inspect":
        from .workbooks import inspect_workbook
        return inspect_workbook(**request.payload,cancelled=cancelled,progress=progress),"workbook"
    if request.action=="excel_preview":
        from .workbook_preview import preview_workbook
        return preview_workbook(request.payload,cancelled=cancelled,progress=progress),"workbook"
    if request.action=="excel_commit":
        from .prepared_inputs import commit_workbook
        return commit_workbook(request,cancelled=cancelled,progress=progress),"input"
    if request.action=="quality":
        from .quality import diagnose
        return diagnose(request.payload,cancelled=cancelled,progress=progress),"quality"
    if request.action in ("prep_preview","prep_commit"):
        from .recipes import prepare
        return prepare(request,cancelled=cancelled,progress=progress),"preparation" if request.action=="prep_preview" else "input"
    raise PreparationError("preparation_unavailable")
