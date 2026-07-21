from autotestdesign.coverage_generation import (
    COVERAGE_GENERATION_SKILL,
    _build_coverage_generation_prompt,
    _normalize_coverage_item,
    _normalize_structured_requirement_input,
    _sort_key_for_coverage_item,
    generate_coverage_items_with_claude,
    identify_coverage_items_with_claude,
)
from autotestdesign.remote_claude import JSON_OUTPUT_END, JSON_OUTPUT_START, RemoteClaudeConfig


def test_normalize_structured_requirement_input_accepts_pipe_delimited_fields():
    row = _normalize_structured_requirement_input(
        {
            "id": "FR-01",
            "requirement_description": "未登录访问受保护资源时跳转到登录页",
            "input_fields": "token | session",
            "data_ranges": "",
            "conditions": "user is not authenticated | protected resource requested",
            "expected_actions": "redirect to login page",
            "risk_score": "82",
            "test_priority": "高",
        },
        1,
    )

    assert row["id"] == "FR-01"
    assert row["input_fields"] == ["token", "session"]
    assert row["conditions"] == ["user is not authenticated", "protected resource requested"]
    assert row["risk_score"] == 82
    assert row["test_priority"] == "High"


def test_normalize_coverage_item_keeps_document_and_legacy_columns():
    item = _normalize_coverage_item(
        {
            "id": "CI-FR-01-01",
            "requirement_id": "FR-01",
            "test_point": "未登录访问受保护资源",
            "coverage_dimension": "条件",
            "suggested_test_method": "决策表测试",
            "test_priority": "高",
            "coverage_status": "covered",
            "linked_test_cases": ["TC-FR-01-001"],
            "extra": "ignored",
        },
        1,
    )

    assert {
        "coverage_id",
        "coverage_item",
        "method",
        "requirement",
        "risk",
        "id",
        "requirement_id",
        "risk_id",
        "test_point",
        "suggested_test_method",
    }.issubset(item)
    assert item["coverage_id"] == "CI-FR-01-01"
    assert item["coverage_item"] == "未登录访问受保护资源"
    assert item["method"] == "Decision Table Testing"
    assert item["requirement"] == "FR-01"
    assert item["suggested_test_method"] == "Decision Table Testing"
    assert item["risk_score"] == 50
    assert item["test_priority"] == "High"
    assert item["coverage_status"] == "Covered"
    assert item["linked_test_cases"] == ["TC-FR-01-001"]


def test_coverage_identification_prompt_requires_coverage_label():
    prompt = _build_coverage_generation_prompt(
        black_box_test_cases=[
            {
                "case_id": "TC-BB-001",
                "technique": "Decision Table Testing",
                "expected_result": "Access is rejected.",
            }
        ],
        structured_requirements=[],
        risk_analysis=[],
    )

    assert '"coverage_label":"DT-001"' in prompt
    assert "Use coverage_label prefixes EP, BV, and DT" in prompt


def test_identify_coverage_rejects_unknown_source_case_ids(monkeypatch):
    response = (
        f"{JSON_OUTPUT_START}\n"
        '{"coverage_items":[{"coverage_id":"CI-001","coverage_label":"DT-001","coverage_item":"Unknown mapping",'
        '"method":"Decision Table Testing","requirement":"FR-01","risk":"R-001",'
        '"source_test_case_ids":["TC-BB-999"],"coverage_dimension":"Decision rule","coverage_status":"Covered"}],'
        '"coverage_mappings":[{"coverage_id":"CI-001","coverage_label":"DT-001","test_case_ids":["TC-BB-999"],'
        '"technique":"Decision Table Testing","coverage_status":"Covered"}]}'
        f"\n{JSON_OUTPUT_END}"
    )

    monkeypatch.setattr("autotestdesign.coverage_generation.ensure_remote_skills", lambda config, skills: [{"skill_id": COVERAGE_GENERATION_SKILL}])
    monkeypatch.setattr("autotestdesign.coverage_generation.run_remote_prompt", lambda prompt, config, skills: response)

    try:
        identify_coverage_items_with_claude(
            black_box_test_cases=[{"case_id": "TC-BB-001", "technique": "Decision Table Testing"}],
            config=RemoteClaudeConfig(enabled=True, host="host", user="root", password="pw", model="m"),
        )
    except ValueError as error:
        assert "not present in black-box input" in str(error)
    else:
        raise AssertionError("unknown source test case IDs must be rejected")


def test_sort_coverage_items_by_priority_then_requirement():
    rows = [
        {"id": "CI-03", "requirement_id": "FR-02", "test_priority": "Low", "risk_score": 20},
        {"id": "CI-02", "requirement_id": "FR-02", "test_priority": "Medium", "risk_score": 60},
        {"id": "CI-01", "requirement_id": "FR-01", "test_priority": "High", "risk_score": 80},
        {"id": "CI-04", "requirement_id": "FR-01", "test_priority": "Medium", "risk_score": 70},
    ]

    sorted_rows = sorted(rows, key=_sort_key_for_coverage_item)

    assert [row["id"] for row in sorted_rows] == ["CI-01", "CI-04", "CI-02", "CI-03"]


def test_generate_coverage_items_retries_when_first_response_is_not_json(monkeypatch):
    responses = iter(
        [
            "Decision Table Testing | FR-01 | explanation only",
            (
                f"{JSON_OUTPUT_START}\n"
                '{"coverage_items":[{"id":"CI-FR-01-01","requirement_id":"FR-01","test_point":"未登录访问受保护资源",'
                '"coverage_dimension":"条件","risk_score":90,"suggested_test_method":"Decision Table Testing","test_priority":"High",'
                '"coverage_status":"Uncovered","linked_test_cases":[],"coverage_criterion":"Decision Table Testing",'
                '"target_coverage_level":"All decision-table rule columns covered","parent_item_id":""}]}\n'
                f"{JSON_OUTPUT_END}"
            ),
        ]
    )

    monkeypatch.setattr("autotestdesign.coverage_generation.ensure_remote_skills", lambda config, skills: [{"skill_id": COVERAGE_GENERATION_SKILL}])
    monkeypatch.setattr("autotestdesign.coverage_generation.run_remote_prompt", lambda prompt, config, skills: next(responses))

    result = generate_coverage_items_with_claude(
        structured_requirements=[
            {
                "id": "FR-01",
                "requirement_description": "未登录访问受保护资源时跳转到登录页",
                "conditions": ["用户未登录"],
                "expected_actions": ["跳转到登录页"],
                "risk_score": 82,
                "test_priority": "High",
            }
        ],
        config=RemoteClaudeConfig(enabled=True, host="host", user="root", password="pw", model="m"),
    )

    assert result["coverage_items"][0]["id"] == "CI-FR-01-01"
    assert result["coverage_items"][0]["risk_score"] == 90


def test_normalize_coverage_item_derives_risk_score_from_requirement_score_and_adjustment():
    item = _normalize_coverage_item(
        {
            "id": "CI-FR-02-01",
            "requirement_id": "FR-02",
            "test_point": "密码错误时拒绝登录",
            "coverage_dimension": "Condition",
            "requirement_risk_score": 82,
            "risk_adjustment": 6,
            "suggested_test_method": "Decision Table Testing",
            "test_priority": "High",
            "coverage_status": "Uncovered",
            "linked_test_cases": [],
        },
        1,
    )

    assert item["risk_score"] == 88


def test_normalize_coverage_item_accepts_alias_fields():
    item = _normalize_coverage_item(
        {
            "item_id": "COV-FR-03-01",
            "req_id": "FR-03",
            "description": "Invalid token is rejected",
            "item_type": "Condition",
            "technique": "decision table",
            "priority": "High",
            "risk_score": 91,
        },
        1,
    )

    assert item["id"] == "COV-FR-03-01"
    assert item["requirement_id"] == "FR-03"
    assert item["test_point"] == "Invalid token is rejected"
    assert item["coverage_dimension"] == "Condition"
    assert item["suggested_test_method"] == "Decision Table Testing"
    assert item["coverage_criterion"] == "Decision Table Testing"
    assert item["test_priority"] == "High"


def test_generate_coverage_items_does_not_retry_non_json_validation_error(monkeypatch):
    calls: list[str] = []

    monkeypatch.setattr("autotestdesign.coverage_generation.ensure_remote_skills", lambda config, skills: [{"skill_id": COVERAGE_GENERATION_SKILL}])

    def fake_run_remote_prompt(prompt, config, skills):
        calls.append(prompt)
        return f"{JSON_OUTPUT_START}\n" + '{"coverage_items":"bad"}' + f"\n{JSON_OUTPUT_END}"

    monkeypatch.setattr("autotestdesign.coverage_generation.run_remote_prompt", fake_run_remote_prompt)

    try:
        generate_coverage_items_with_claude(
            structured_requirements=[
                {
                    "id": "FR-01",
                    "requirement_description": "未登录访问受保护资源时跳转到登录页",
                    "conditions": ["用户未登录"],
                    "expected_actions": ["跳转到登录页"],
                    "risk_score": 82,
                    "test_priority": "High",
                }
            ],
            config=RemoteClaudeConfig(enabled=True, host="host", user="root", password="pw", model="m"),
        )
    except ValueError as error:
        assert "coverage_items 必须是数组" in str(error)
    else:
        raise AssertionError("Expected ValueError")

    assert len(calls) == 1
