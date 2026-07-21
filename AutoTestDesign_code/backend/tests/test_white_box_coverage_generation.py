from autotestdesign.white_box_coverage_generation import (
    _normalize_white_box_coverage_item,
    _sort_key_for_white_box_coverage_item,
)


def test_normalize_white_box_coverage_item_keeps_expected_columns():
    row = _normalize_white_box_coverage_item(
        {
            "id": "WBC-FR-01-001",
            "requirement_id": "FR-01",
            "source_file": "app/auth.py",
            "source_symbol": "authenticate_user",
            "branch_or_path": "deleted user guard",
            "coverage_dimension": "Branch",
            "code_evidence": "deleted status is checked before issuing token",
            "test_priority": "高",
            "linked_white_box_tests": "WB-FR-01-001",
        },
        1,
    )

    assert set(row) == {
        "id",
        "requirement_id",
        "source_file",
        "source_symbol",
        "branch_or_path",
        "coverage_dimension",
        "code_evidence",
        "line_number",
        "complexity",
        "test_priority",
        "linked_white_box_tests",
        "input_conditions",
        "expected_path_outcome",
        "risk_level",
    }
    assert row["linked_white_box_tests"] == ["WB-FR-01-001"]
    assert row["test_priority"] == "High"


def test_sort_white_box_coverage_items_by_priority_then_requirement():
    rows = [
        {"id": "WBC-03", "requirement_id": "FR-02", "test_priority": "Low"},
        {"id": "WBC-02", "requirement_id": "FR-01", "test_priority": "Medium"},
        {"id": "WBC-01", "requirement_id": "FR-01", "test_priority": "High"},
    ]

    sorted_rows = sorted(rows, key=_sort_key_for_white_box_coverage_item)

    assert [row["id"] for row in sorted_rows] == ["WBC-01", "WBC-02", "WBC-03"]
