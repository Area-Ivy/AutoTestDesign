from autotestdesign.code_white_box_generation import (
    _normalize_white_box_artifact,
    _sort_key_for_white_box_artifact,
)


def test_normalize_white_box_artifact_keeps_expected_columns():
    row = _normalize_white_box_artifact(
        {
            "id": "WB-FR-01-001",
            "requirement_id": "FR-01",
            "related_coverage_items": "CI-FR-01-01 | CI-FR-01-02",
            "source_file": "app/auth.py",
            "source_symbol": "authenticate_user",
            "branch_or_path": "deleted user rejection branch",
            "code_evidence": "status == deleted is checked before token issuance",
            "test_steps": "create deleted user | submit valid credentials | verify rejection",
            "expected_result": "reject login and do not issue token",
            "test_priority": "高",
            "extra": "ignored",
        },
        1,
    )

    assert set(row) == {
        "id",
        "requirement_id",
        "related_coverage_items",
        "source_file",
        "source_symbol",
        "branch_or_path",
        "code_evidence",
        "technique_type",
        "test_steps",
        "test_data",
        "preconditions",
        "expected_result",
        "test_priority",
    }
    assert row["related_coverage_items"] == ["CI-FR-01-01", "CI-FR-01-02"]
    assert row["test_steps"] == ["create deleted user", "submit valid credentials", "verify rejection"]
    assert row["test_priority"] == "High"


def test_sort_white_box_artifacts_by_priority_then_requirement():
    rows = [
        {"id": "WB-03", "requirement_id": "FR-02", "test_priority": "Low"},
        {"id": "WB-02", "requirement_id": "FR-01", "test_priority": "Medium"},
        {"id": "WB-01", "requirement_id": "FR-01", "test_priority": "High"},
    ]

    sorted_rows = sorted(rows, key=_sort_key_for_white_box_artifact)

    assert [row["id"] for row in sorted_rows] == ["WB-01", "WB-02", "WB-03"]
