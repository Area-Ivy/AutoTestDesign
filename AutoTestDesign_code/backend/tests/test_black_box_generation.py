from autotestdesign.black_box_generation import (
    _build_black_box_from_requirements_prompt,
    _normalize_black_box_test,
    _normalize_coverage_item_input,
    _normalize_structured_requirement_input,
    _sort_key_for_black_box_test,
)


def test_normalize_coverage_item_input_keeps_required_fields():
    item = _normalize_coverage_item_input(
        {
            "id": "CI-FR-01-01",
            "requirement_id": "FR-01",
            "test_point": "未登录访问受保护资源",
            "coverage_dimension": "条件",
            "suggested_test_method": "Decision Table Testing",
            "test_priority": "高",
            "coverage_status": "Uncovered",
            "linked_test_cases": [],
            "extra": "ignored",
        },
        1,
    )

    assert item["coverage_id"] == "CI-FR-01-01"
    assert item["id"] == "CI-FR-01-01"
    assert item["requirement_id"] == "FR-01"
    assert item["risk_id"] == ""
    assert item["test_point"] == "未登录访问受保护资源"
    assert item["coverage_dimension"] == "条件"
    assert item["risk_score"] == 50
    assert item["suggested_test_method"] == "Decision Table Testing"
    assert item["test_priority"] == "High"


def test_structured_requirement_black_box_prompt_does_not_require_coverage_input():
    requirement = _normalize_structured_requirement_input(
        {
            "requirement_id": "FR-01",
            "requirement": "Password length must be between 8 and 64 characters.",
            "input_fields": "password",
            "data_ranges": "8 | 64",
            "conditions": "password is submitted",
            "expected_actions": "reject invalid password",
        },
        1,
    )
    prompt = _build_black_box_from_requirements_prompt(
        [requirement],
        [{"requirement_id": "FR-01", "risk_id": "R-001", "risk_score": 80, "priority": "High"}],
    )

    assert "Do not require coverage_items or coverage_strategies" in prompt
    assert "Equivalence Partitioning" in prompt
    assert "Boundary Value Analysis" in prompt
    assert "Decision Table Testing" in prompt
    assert '"coverage":""' not in prompt
    assert '"coverage_item_id":""' not in prompt
    assert '"coverage_item_ids":[]' not in prompt


def test_normalize_black_box_test_keeps_traceability_fields():
    row = _normalize_black_box_test(
        {
            "id": "TC-FR-01-01",
            "requirement_id": "FR-01",
            "coverage_item_id": "CI-FR-01-01",
            "test_method": "决策表",
            "title": "未登录访问受保护资源",
            "preconditions": "用户未登录",
            "test_steps": ["访问受保护资源"],
            "test_data": "无",
            "expected_result": "跳转到登录页",
            "test_priority": "中",
        },
        1,
        {"CI-FR-01-01": "Decision Table Testing"},
    )

    assert row["requirement_id"] == "FR-01"
    assert "coverage" not in row
    assert "coverage_item_id" not in row
    assert "coverage_item_ids" not in row
    assert row["test_method"] == "Decision Table Testing"
    assert row["preconditions"] == ["用户未登录"]
    assert row["test_data"] == ["无"]
    assert row["risk_score"] == 56
    assert row["test_priority"] == "Medium"


def test_normalize_black_box_test_supports_additional_methods():
    row = _normalize_black_box_test(
        {
            "id": "TC-FR-01-02",
            "requirement_id": "FR-01",
            "coverage_item_id": "CI-FR-01-02",
            "test_method": "状态迁移测试",
            "title": "状态相关访问控制",
            "preconditions": [],
            "test_steps": [],
            "test_data": [],
            "expected_result": "状态切换后拒绝访问",
            "test_priority": "高",
        },
        2,
        {"CI-FR-01-02": "State Transition Testing"},
    )

    assert row["test_method"] == "State Transition Testing"


def test_normalize_black_box_test_supports_iso_extended_methods():
    classification_row = _normalize_black_box_test(
        {
            "id": "TC-FR-01-04",
            "requirement_id": "FR-01",
            "coverage_item_id": "CI-FR-01-04",
            "test_method": "分类树方法",
            "title": "分类树测试",
            "preconditions": [],
            "test_steps": [],
            "test_data": [],
            "expected_result": "按分类组合验证结果",
            "test_priority": "高",
        },
        4,
        {"CI-FR-01-04": "Classification Tree Method"},
    )
    scenario_row = _normalize_black_box_test(
        {
            "id": "TC-FR-01-05",
            "requirement_id": "FR-01",
            "coverage_item_id": "CI-FR-01-05",
            "test_method": "场景测试",
            "title": "场景测试",
            "preconditions": [],
            "test_steps": [],
            "test_data": [],
            "expected_result": "端到端流程完成",
            "test_priority": "高",
        },
        5,
        {"CI-FR-01-05": "Scenario Testing"},
    )

    assert classification_row["test_method"] == "Classification Tree Method"
    assert scenario_row["test_method"] == "Scenario Testing"


def test_preferred_strategy_method_overrides_model_method_when_present():
    row = _normalize_black_box_test(
        {
            "id": "TC-FR-01-03",
            "requirement_id": "FR-01",
            "coverage_item_id": "CI-FR-01-03",
            "test_method": "Equivalence Partitioning",
            "title": "策略页指定决策表",
            "preconditions": [],
            "test_steps": [],
            "test_data": [],
            "expected_result": "返回受控结果",
            "test_priority": "高",
        },
        3,
        {"CI-FR-01-03": "Decision Table Testing"},
    )

    assert row["test_method"] == "Decision Table Testing"


def test_sort_black_box_tests_by_priority_requirement_and_method():
    rows = [
        {"id": "TC-03", "requirement_id": "FR-02", "test_method": "Decision Table Testing", "test_priority": "Low", "risk_score": 40},
        {"id": "TC-02", "requirement_id": "FR-01", "test_method": "Boundary Value Analysis", "test_priority": "High", "risk_score": 82},
        {"id": "TC-01", "requirement_id": "FR-01", "test_method": "Equivalence Partitioning", "test_priority": "High", "risk_score": 88},
    ]

    sorted_rows = sorted(rows, key=_sort_key_for_black_box_test)

    assert [row["id"] for row in sorted_rows] == ["TC-01", "TC-02", "TC-03"]


def test_normalize_black_box_test_derives_risk_score_from_coverage_item_score():
    row = _normalize_black_box_test(
        {
            "id": "TC-FR-01-06",
            "requirement_id": "FR-01",
            "coverage_item_id": "CI-FR-01-06",
            "test_method": "Boundary Value Analysis",
            "title": "边界值测试",
            "preconditions": [],
            "test_steps": [],
            "test_data": [],
            "expected_result": "返回边界值校验结果",
            "test_priority": "高",
        },
        6,
        {"CI-FR-01-06": "Boundary Value Analysis"},
        {"CI-FR-01-06": 84},
    )

    assert row["risk_score"] == 88


def test_normalize_black_box_test_accepts_alias_fields_and_inherits_requirement():
    row = _normalize_black_box_test(
        {
            "test_case_id": "TC-FR-02-ALIAS",
            "coverage_item_ids": ["CI-FR-02-01"],
            "technique": "boundary",
            "name": "Boundary alias row",
            "steps": "Enter minimum value | Submit",
            "expected": "The request is accepted at the boundary.",
            "priority": "High",
        },
        7,
        {"CI-FR-02-01": "Boundary Value Analysis"},
        {"CI-FR-02-01": 80},
        {"CI-FR-02-01": "R-002"},
        {"CI-FR-02-01": "FR-02"},
    )

    assert row["id"] == "TC-FR-02-ALIAS"
    assert row["requirement_id"] == "FR-02"
    assert row["risk_id"] == "R-002"
    assert "coverage" not in row
    assert "coverage_item_id" not in row
    assert "coverage_item_ids" not in row
    assert row["test_method"] == "Boundary Value Analysis"
    assert row["test_steps"] == ["Enter minimum value", "Submit"]
    assert row["expected_result"] == "The request is accepted at the boundary."
