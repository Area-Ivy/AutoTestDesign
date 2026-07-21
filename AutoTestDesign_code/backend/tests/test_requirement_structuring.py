from autotestdesign.parser import parse_plain_text, parse_requirements
from autotestdesign.requirement_structuring import (
    _normalize_coverage_item,
    _sort_key_for_coverage_item,
    import_requirements,
    preview_requirement_import,
    structure_requirement_content_with_claude,
)
from autotestdesign.remote_claude import JSON_OUTPUT_END, JSON_OUTPUT_START, RemoteClaudeConfig


def test_import_requirements_supports_csv_plain_text_and_manual():
    csv_payload = "\n".join(
        [
            "requirement_id,module,title,raw_text,source",
            "REQ-001,Authentication,Login success,When a user enters valid credentials the system shall authenticate the user.,csv",
        ]
    )
    csv_items = import_requirements("csv", csv_payload)
    text_items = import_requirements(
        "plain_text",
        "REQ-002: When the password is invalid, the system shall reject the login attempt.",
        module="Authentication",
    )
    manual_items = import_requirements(
        "manual",
        "用户名必须为 3 到 20 个字符。\n密码必须至少包含一个数字。",
        module="Authentication",
    )

    assert csv_items[0].requirement_id == "REQ-001"
    assert text_items[0].requirement_id == "REQ-002"
    assert len(manual_items) == 2
    assert manual_items[0].source == "manual"


def test_preview_requirement_import_returns_local_parse_preview():
    payload = preview_requirement_import(
        "plain_text",
        "REQ-003: When the account is locked, the system shall deny access.",
        module="Authentication",
    )

    assert payload["count"] == 1
    assert payload["requirements"][0]["requirement_id"] == "REQ-003"
    assert payload["preview"][0]["requirement"]["requirement_id"] == "REQ-003"
    assert isinstance(payload["preview"][0]["coverage_items"], list)


def test_import_requirements_supports_chinese_header_loose_csv():
    payload = "\n".join(
        [
            "需求编号,需求名称,需求描述,验收标准",
            "FR-01,登录页入口,系统应提供统一登录页，未登录访问受保护资源时跳转到登录页,未登录访问业务页面时系统跳转到登录页",
            "FR-02,Ajax 未登录响应,当 Ajax 请求处于未登录或超时状态时系统应返回 JSON 提示信息,Ajax 请求未登录时返回明确 JSON 错误信息",
        ]
    )

    items = import_requirements("csv", payload)

    assert len(items) == 2
    assert items[0].requirement_id == "FR-01"
    assert items[0].title == "登录页入口"
    assert "验收标准" in items[0].raw_text


def test_normalize_coverage_item_keeps_expected_fields():
    row = _normalize_coverage_item(
        {
            "id": "FR-01",
            "risk_id": "R-FR-01",
            "test_point": "Active users can log in",
            "coverage_dimension": "State",
            "risk_score": 88,
            "suggested_test_method": "Equivalence Partitioning",
            "test_priority": "High",
            "coverage_status": "Uncovered",
            "linked_test_cases": [],
            "coverage_criterion": "Equivalence Partitioning",
            "target_coverage_level": "One test case per partition class",
            "parent_item_id": "",
        },
        1,
    )

    assert set(row) == {
        "id",
        "requirement_id",
        "risk_id",
        "test_point",
        "coverage_dimension",
        "risk_score",
        "suggested_test_method",
        "test_priority",
        "coverage_status",
        "linked_test_cases",
        "coverage_criterion",
        "target_coverage_level",
        "parent_item_id",
    }
    assert row["id"] == "FR-01"
    assert row["risk_score"] == 88
    assert row["test_priority"] == "High"


def test_sort_coverage_items_by_priority_then_risk():
    rows = [
        {"id": "FR-03", "risk_score": 55, "test_priority": "Low"},
        {"id": "FR-02", "risk_score": 70, "test_priority": "Medium"},
        {"id": "FR-01", "risk_score": 85, "test_priority": "High"},
        {"id": "FR-04", "risk_score": 90, "test_priority": "Medium"},
    ]

    sorted_rows = sorted(rows, key=_sort_key_for_coverage_item)

    assert [row["id"] for row in sorted_rows] == ["FR-01", "FR-04", "FR-02", "FR-03"]


def test_parse_plain_text_splits_concatenated_requirement_ids():
    payload = (
        "FR-01登录页入口系统应提供统一登录页，未登录访问受保护资源时跳转到登录页"
        "FR-02Ajax 未登录响应当 Ajax 请求处于未登录或超时状态时系统应返回 JSON 提示信息"
    )

    items = parse_plain_text(payload, module="Authentication")

    assert [item.requirement_id for item in items] == ["FR-01", "FR-02"]
    assert "登录页入口" in items[0].raw_text
    assert "Ajax 未登录响应" in items[1].raw_text


def test_remote_structuring_returns_structured_requirements_and_coverage_contract(monkeypatch):
    monkeypatch.setattr("autotestdesign.requirement_structuring.ensure_remote_skills", lambda config, skills: [{"skill_id": "requirement-structuring"}])
    monkeypatch.setattr(
        "autotestdesign.requirement_structuring.run_remote_prompt",
        lambda prompt, config, skills: (
            f"{JSON_OUTPUT_START}\n"
            '{"coverage_items":[{"id":"FR-01","risk_id":"R-FR-01","test_point":"未登录访问受保护资源",'
            '"coverage_dimension":"Authentication","risk_score":82,"test_priority":"High",'
            '"suggested_test_method":"Decision Table Testing","coverage_status":"Uncovered","linked_test_cases":[]}]}\n'
            f"{JSON_OUTPUT_END}"
        ),
    )

    result = structure_requirement_content_with_claude(
        source_type="plain_text",
        content="FR-01: When a user is not authenticated, the system shall redirect protected resources to the login page.",
        module="Authentication",
        config=RemoteClaudeConfig(enabled=True, host="host", user="root", password="pw", model="m"),
    )

    assert result["structured_requirements"][0]["id"] == "FR-01"
    assert result["coverage_items"][0]["id"].startswith("CI-FR-01")
    assert result["coverage_items"][0]["requirement_id"] == "FR-01"
    assert result["coverage_items"][0]["suggested_test_method"] == "Decision Table Testing"
