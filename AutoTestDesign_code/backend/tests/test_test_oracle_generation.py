from autotestdesign.test_oracle_generation import (
    _normalize_confidence,
    _normalize_test_oracle,
    _sort_key_for_test_oracle,
)


def test_normalize_test_oracle_keeps_expected_columns():
    row = _normalize_test_oracle(
        {
            "id": "ORACLE-TC-001",
            "test_case_id": "TC-001",
            "requirement_id": "FR-01",
            "coverage_item_id": "CI-FR-01-01",
            "test_data": "username: valid | password: valid",
            "expected_result": "允许登录并签发 Token",
            "oracle_basis": "FR-01 明确要求正确凭证可登录。",
            "confidence": "high",
            "review_required": "false",
            "extra": "ignored",
        },
        1,
    )

    assert set(row) == {
        "id",
        "test_case_id",
        "requirement_id",
        "coverage_item_id",
        "test_data",
        "expected_result",
        "oracle_basis",
        "confidence",
        "review_required",
    }
    assert row["test_data"] == ["username: valid", "password: valid"]
    assert row["confidence"] == "High"
    assert row["review_required"] is False


def test_normalize_confidence_defaults_to_medium():
    assert _normalize_confidence("High") == "High"
    assert _normalize_confidence("Low") == "Low"
    assert _normalize_confidence("unknown") == "Medium"


def test_sort_test_oracles_by_requirement_then_test_case():
    rows = [
        {"requirement_id": "FR-02", "test_case_id": "TC-003"},
        {"requirement_id": "FR-01", "test_case_id": "TC-002"},
        {"requirement_id": "FR-01", "test_case_id": "TC-001"},
    ]

    sorted_rows = sorted(rows, key=_sort_key_for_test_oracle)

    assert [row["test_case_id"] for row in sorted_rows] == ["TC-001", "TC-002", "TC-003"]


def test_normalize_test_oracle_accepts_alias_fields():
    row = _normalize_test_oracle(
        {
            "oracle_id": "ORACLE-ALIAS",
            "test_id": "TC-ALIAS",
            "req_id": "FR-09",
            "coverage_item_ids": ["CI-FR-09-01"],
            "test_data": ["role: guest"],
            "expected": "The action is rejected.",
            "basis": "Guest users do not satisfy the authorization rule.",
            "confidence": "low",
            "review_required": "yes",
        },
        2,
    )

    assert row["id"] == "ORACLE-ALIAS"
    assert row["test_case_id"] == "TC-ALIAS"
    assert row["requirement_id"] == "FR-09"
    assert row["coverage_item_id"] == "CI-FR-09-01"
    assert row["expected_result"] == "The action is rejected."
    assert row["oracle_basis"] == "Guest users do not satisfy the authorization rule."
    assert row["confidence"] == "Low"
    assert row["review_required"] is True
