import pytest
from dataparadox.contracts import FilterNode
from dataparadox.data import load_dataset
from dataparadox.population import baseline_frame, compare_frames, reference_frame, exclude_whole_category


@pytest.fixture
def data(tmp_path):
    p = tmp_path / "x.csv"
    p.write_text("g,s,n\nA,easy,10\nB,easy,2\nA,,90\nB,,90\n")
    return load_dataset(p)


def test_filter_exact_numeric_comparison_and_actual_identity(data):
    allrows = baseline_frame(data, [])
    a = baseline_frame(data, [FilterNode(op="gt", column="n", value=2)])
    b = baseline_frame(data, [FilterNode(op="eq", column="g", value="A")])
    assert a.row_count == 3
    assert compare_frames(allrows, a) == "changed"
    assert compare_frames(b, baseline_frame(data, [FilterNode(op="in", column="n", value=[10,90]), FilterNode(op="eq",column="g",value="A")])) == "same"
    # Equal row counts alone cannot establish identical populations.
    c = baseline_frame(data, [FilterNode(op="eq",column="g",value="B")])
    assert c.row_count == b.row_count and compare_frames(b, c) == "changed"


def test_reference_missingness_and_approved_exclusion(data):
    original = baseline_frame(data, [])
    deferred, why = reference_frame(data, original, "s", "defer", "g")
    assert deferred is None and why["missing_row_count"] == 2
    reference, accounting = reference_frame(data, original, "s", "complete_case_with_accounting", "g")
    assert compare_frames(original, reference) == "changed"
    assert accounting["removed_rows_by_group"] == {"A":1,"B":1}
    removed = exclude_whole_category(data, reference, "s", "easy")
    assert removed.row_count == 0 and len(removed.population_change_steps) == 2


def test_not_and_unknown_columns(data):
    f = FilterNode(op="not", children=[FilterNode(op="eq",column="g",value="A")])
    assert baseline_frame(data,[f]).row_count == 2
    with pytest.raises(ValueError): baseline_frame(data,[FilterNode(op="eq",column="__import__('os')",value="a")])
