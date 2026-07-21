from __future__ import annotations

import json
from dataclasses import replace
from typing import Any

from .regeneration import append_regeneration_instructions
from .remote_claude import RemoteClaudeConfig, ensure_remote_skills, extract_json_payload, run_remote_prompt


BLACK_BOX_SKILL = "black-box-test-design"
ISO_BASELINE_METHODS = [
    "Equivalence Partitioning",
    "Boundary Value Analysis",
    "Decision Table Testing",
]
ALLOWED_METHODS = {
    "Equivalence Partitioning",
    "Boundary Value Analysis",
    "Decision Table Testing",
    "State Transition Testing",
    "Classification Tree Method",
    "Syntax Testing",
    "Combinatorial Test Design Techniques",
    "Cause-Effect Graphing",
    "Scenario Testing",
    "Random Testing",
    "Metamorphic Testing",
    "Requirements-Based Testing",
}


def generate_black_box_tests_with_claude(
    coverage_items: list[dict[str, Any]],
    config: RemoteClaudeConfig,
    remote_workdir: str | None = None,
    regeneration_context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if not coverage_items:
        raise ValueError("没有可用于黑盒测试设计的覆盖项。")
    if not config.is_configured():
        raise RuntimeError("Remote Claude Code is not fully configured.")

    normalized_coverage_items = [
        _normalize_coverage_item_input(item, index)
        for index, item in enumerate(coverage_items, start=1)
        if isinstance(item, dict)
    ]
    if not normalized_coverage_items:
        raise ValueError("覆盖项为空，无法生成黑盒测试用例。")
    preferred_method_by_coverage_id = {
        item["id"]: item.get("suggested_test_method", "Equivalence Partitioning")
        for item in normalized_coverage_items
    }
    coverage_risk_by_id = {
        item["id"]: _normalize_risk_score(item.get("risk_score"))
        for item in normalized_coverage_items
    }
    coverage_risk_id_by_id = {
        item["id"]: str(item.get("risk_id", "")).strip()
        for item in normalized_coverage_items
    }
    coverage_requirement_by_id = {
        item["id"]: str(item.get("requirement_id", "")).strip()
        for item in normalized_coverage_items
    }

    runtime_config = replace(config, remote_workdir=(remote_workdir or config.remote_workdir))
    deployed_skills = ensure_remote_skills(runtime_config, [BLACK_BOX_SKILL])
    prompt = _build_black_box_prompt(normalized_coverage_items, regeneration_context=regeneration_context)
    response = run_remote_prompt(prompt, runtime_config, [BLACK_BOX_SKILL])
    payload = extract_json_payload(response)
    items = payload.get("black_box_test_cases", payload.get("test_cases", []))
    if not isinstance(items, list):
        raise ValueError("远端黑盒测试结果格式无效：black_box_test_cases 必须是数组。")

    test_cases = [
        _normalize_black_box_test(
            item,
            index,
            preferred_method_by_coverage_id,
            coverage_risk_by_id,
            coverage_risk_id_by_id,
            coverage_requirement_by_id,
        )
        for index, item in enumerate(items, start=1)
        if isinstance(item, dict)
    ]
    test_cases.sort(key=_sort_key_for_black_box_test)
    return {
        "black_box_test_cases": test_cases,
        "deployed_skills": deployed_skills,
        "_raw_response": response,
    }


def generate_black_box_tests_from_requirements_with_claude(
    structured_requirements: list[dict[str, Any]],
    risk_analysis: list[dict[str, Any]],
    config: RemoteClaudeConfig,
    remote_workdir: str | None = None,
    regeneration_context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if not structured_requirements:
        raise ValueError("没有可用于黑盒测试设计的结构化需求。")
    if not config.is_configured():
        raise RuntimeError("Remote Claude Code is not fully configured.")

    normalized_requirements = [
        _normalize_structured_requirement_input(item, index)
        for index, item in enumerate(structured_requirements, start=1)
        if isinstance(item, dict)
    ]
    normalized_risks = [
        _normalize_risk_input(item)
        for item in risk_analysis
        if isinstance(item, dict)
    ]
    if not normalized_requirements:
        raise ValueError("结构化需求为空，无法生成黑盒测试用例。")

    risk_by_requirement = {
        item["requirement_id"]: item
        for item in normalized_risks
        if item.get("requirement_id")
    }
    runtime_config = replace(config, remote_workdir=(remote_workdir or config.remote_workdir))
    deployed_skills = ensure_remote_skills(runtime_config, [BLACK_BOX_SKILL])
    prompt = _build_black_box_from_requirements_prompt(normalized_requirements, normalized_risks, regeneration_context=regeneration_context)
    response = run_remote_prompt(prompt, runtime_config, [BLACK_BOX_SKILL])
    payload = extract_json_payload(response)
    items = payload.get("black_box_test_cases", payload.get("test_cases", []))
    if not isinstance(items, list):
        raise ValueError("远端黑盒测试结果格式无效：black_box_test_cases 必须是数组。")

    test_cases = [
        _normalize_black_box_test(item, index)
        for index, item in enumerate(items, start=1)
        if isinstance(item, dict)
    ]
    for row in test_cases:
        risk = risk_by_requirement.get(row["requirement_id"], {})
        row["risk_id"] = row.get("risk_id") or risk.get("risk_id", "")
        row["risk"] = row["risk_id"]
        row["risk_score"] = row.get("risk_score") or risk.get("risk_score", 50)
    test_cases.sort(key=_sort_key_for_black_box_test)
    return {
        "black_box_test_cases": test_cases,
        "deployed_skills": deployed_skills,
        "_raw_response": response,
    }


def _normalize_coverage_item_input(item: dict[str, Any], index: int) -> dict[str, Any]:
    item_id = str(item.get("coverage_id") or item.get("id") or item.get("item_id") or item.get("coverage_item_id") or f"CI-{index:03d}").strip() or f"CI-{index:03d}"
    suggested_method = item.get("selected_method") or item.get("method") or item.get("suggested_test_method") or item.get("test_method") or item.get("technique") or item.get("coverage_criterion")
    return {
        "id": item_id,
        "coverage_id": item_id,
        "requirement_id": str(item.get("requirement") or item.get("requirement_id") or item.get("req_id") or "").strip(),
        "risk_id": str(item.get("risk") or item.get("risk_id", "")).strip(),
        "test_point": str(item.get("coverage_point") or item.get("coverage_item") or item.get("test_point") or item.get("description") or "").strip(),
        "coverage_dimension": str(item.get("coverage_dimension") or item.get("item_type") or item.get("coverage_type") or "").strip(),
        "risk_score": _normalize_risk_score(item.get("risk_score")),
        "suggested_test_method": _normalize_method(suggested_method),
        "test_priority": _normalize_priority(item.get("test_priority") or item.get("priority")),
    }


def _build_black_box_prompt(coverage_items: list[dict[str, Any]], regeneration_context: dict[str, Any] | None = None) -> str:
    payload = json.dumps(coverage_items, ensure_ascii=False, separators=(",", ":"))
    schema_blob = json.dumps(
        {
            "black_box_test_cases": [
                {
                    "case_id": "TC-QA-001",
                    "case_name": "Login required for all Q&A page",
                    "req": "QA-FR-01",
                    "risk": "QA-R-001",
                    "technique": "Decision Table Testing",
                    "priority": "High",
                    "input": "Anonymous GET /qa/indexed/",
                    "expected_result": "系统跳转到登录页",
                }
            ]
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )
    prompt = (
        "Apply the legacy black-box-test-design skill to these reviewed coverage items, "
        "but return initial black-box cases without coverage fields. "
        f"Output schema: {schema_blob}. "
        f"Coverage items: {payload}"
    )
    return append_regeneration_instructions(prompt, regeneration_context)


def _normalize_structured_requirement_input(item: dict[str, Any], index: int) -> dict[str, Any]:
    nested = item.get("requirement") if isinstance(item.get("requirement"), dict) else {}
    requirement_id = str(
        item.get("requirement_id")
        or item.get("id")
        or nested.get("requirement_id")
        or nested.get("id")
        or f"REQ-{index:03d}"
    ).strip()
    return {
        "id": requirement_id,
        "requirement_id": requirement_id,
        "requirement_description": str(
            (
                nested.get("raw_text")
                or nested.get("title")
                or item.get("requirement_description")
                or item.get("raw_text")
                or item.get("description")
                or ""
            )
            if isinstance(item.get("requirement"), dict)
            else (
                item.get("requirement")
                or item.get("requirement_description")
                or item.get("raw_text")
                or item.get("description")
                or ""
            )
        ).strip(),
        "input_fields": _normalize_text_array(item.get("input_fields")),
        "data_ranges": _normalize_text_array(item.get("data_ranges")),
        "conditions": _normalize_text_array(item.get("conditions")),
        "expected_actions": _normalize_text_array(item.get("expected_action") or item.get("expected_actions")),
        "risk_score": _normalize_risk_score(item.get("risk_score")),
        "test_priority": _normalize_priority(item.get("test_priority") or item.get("priority")),
    }


def _normalize_risk_input(item: dict[str, Any]) -> dict[str, Any]:
    requirement_id = str(item.get("requirement") or item.get("requirement_id") or item.get("req_id") or "").strip()
    return {
        "requirement_id": requirement_id,
        "risk_id": str(item.get("risk_id") or "").strip(),
        "risk_score": _normalize_risk_score(item.get("risk_score") or item.get("score") or item.get("total_score")),
        "priority": _normalize_priority(item.get("priority") or item.get("test_priority")),
        "risk_statement": str(item.get("risk_statement") or item.get("rationale") or "").strip(),
    }


def _build_black_box_from_requirements_prompt(
    structured_requirements: list[dict[str, Any]],
    risk_analysis: list[dict[str, Any]],
    regeneration_context: dict[str, Any] | None = None,
) -> str:
    payload = json.dumps(
        {
            "structured_requirements": structured_requirements,
            "risk_analysis": risk_analysis,
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )
    schema_blob = json.dumps(
        {
            "black_box_test_cases": [
                {
                    "case_id": "TC-QA-001",
                    "case_name": "Anonymous access is redirected",
                    "req": "QA-FR-01",
                    "risk": "QA-R-001",
                    "technique": "Decision Table Testing",
                    "priority": "High",
                    "input": "Anonymous GET /qa/indexed/",
                    "expected_result": "302 redirect to login",
                }
            ]
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )
    prompt = (
        "Apply the black-box-test-design skill to structured requirements and requirement risk analysis. "
        "Do not require coverage_items or coverage_strategies as input. "
        "Generate an initial black-box suite before coverage identification. "
        "The whole suite must include all three ISO/IEC/IEEE 29119-4 techniques: "
        "Equivalence Partitioning, Boundary Value Analysis, and Decision Table Testing. "
        "If one requirement is not suitable for every technique, distribute the three techniques across the suite. "
        "Do not output coverage, coverage_item_id, or coverage_item_ids because coverage IDs are identified after this step. "
        f"Output schema: {schema_blob}. "
        f"Inputs: {payload}"
    )
    return append_regeneration_instructions(prompt, regeneration_context)


def _normalize_black_box_test(
    item: dict[str, Any],
    index: int,
    preferred_method_by_coverage_id: dict[str, str] | None = None,
    coverage_risk_by_id: dict[str, int] | None = None,
    coverage_risk_id_by_id: dict[str, str] | None = None,
    coverage_requirement_by_id: dict[str, str] | None = None,
) -> dict[str, Any]:
    coverage_item_id = _normalize_coverage_item_id(item.get("coverage") or item.get("coverage_item_id") or item.get("coverage_item_ids") or item.get("coverage_id"))
    preferred_method = (
        preferred_method_by_coverage_id.get(coverage_item_id, "")
        if preferred_method_by_coverage_id and coverage_item_id
        else ""
    )
    test_method = _normalize_method(preferred_method or item.get("technique") or item.get("test_method") or item.get("method"))
    base_risk_score = coverage_risk_by_id.get(coverage_item_id, 50) if coverage_risk_by_id and coverage_item_id else 50
    inherited_risk_id = coverage_risk_id_by_id.get(coverage_item_id, "") if coverage_risk_id_by_id and coverage_item_id else ""
    inherited_requirement_id = coverage_requirement_by_id.get(coverage_item_id, "") if coverage_requirement_by_id and coverage_item_id else ""
    test_id = str(item.get("case_id") or item.get("id") or item.get("test_id") or item.get("test_case_id") or f"TC-{index:03d}").strip() or f"TC-{index:03d}"
    requirement_id = str(item.get("req") or item.get("requirement_id") or item.get("req_id") or inherited_requirement_id).strip()
    risk_id = str(item.get("risk") or item.get("risk_id") or inherited_risk_id).strip()
    title = str(item.get("case_name") or item.get("title") or item.get("name") or "").strip()
    test_data = _normalize_text_array(item.get("input") or item.get("test_data"))
    priority = _normalize_priority(item.get("priority") or item.get("test_priority"))
    expected = str(item.get("expected_result") or item.get("expected") or item.get("oracle") or "").strip()
    return {
        "case_id": test_id,
        "case_name": title,
        "req": requirement_id,
        "risk": risk_id,
        "technique": test_method,
        "priority": priority,
        "input": " | ".join(test_data),
        "expected_result": expected,
        # Legacy aliases retained for existing pages/export helpers.
        "id": test_id,
        "requirement_id": requirement_id,
        "risk_id": risk_id,
        "test_method": test_method,
        "title": title,
        "preconditions": _normalize_text_array(item.get("preconditions")),
        "test_steps": _normalize_text_array(item.get("test_steps") or item.get("steps")),
        "test_data": test_data,
        "expected_result": expected,
        "risk_score": _normalize_test_case_risk_score(item, base_risk_score, test_method),
        "test_priority": priority,
        "post_conditions": _normalize_text_array(item.get("post_conditions")),
        "test_level": _normalize_test_level(item.get("test_level")),
        "test_type": _normalize_test_type(item.get("test_type")),
        "execution_status": _normalize_execution_status(item.get("execution_status")),
    }


def _normalize_text_array(value: Any) -> list[str]:
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    text = str(value or "").strip()
    if not text:
        return []
    return [part.strip() for part in text.split("|") if part.strip()]


def _normalize_coverage_item_id(value: Any) -> str:
    if isinstance(value, list):
        return "; ".join(str(item).strip() for item in value if str(item).strip())
    return str(value or "").strip()


def _normalize_priority(value: Any) -> str:
    text = str(value or "").strip().lower()
    if text in {"high", "h", "高"}:
        return "High"
    if text in {"low", "l", "低"}:
        return "Low"
    return "Medium"


def _normalize_method(value: Any) -> str:
    text = str(value or "").strip().lower()
    if "boundary" in text or "边界" in text:
        return "Boundary Value Analysis"
    if "decision" in text or "决策" in text:
        return "Decision Table Testing"
    if "state" in text or "状态" in text:
        return "State Transition Testing"
    if "classification" in text or "分类树" in text:
        return "Classification Tree Method"
    if "syntax" in text or "语法" in text:
        return "Syntax Testing"
    if "combin" in text or "组合" in text:
        return "Combinatorial Test Design Techniques"
    if "cause" in text or "effect" in text or "因果" in text:
        return "Cause-Effect Graphing"
    if "scenario" in text or "场景" in text:
        return "Scenario Testing"
    if "random" in text or "随机" in text:
        return "Random Testing"
    if "metamorphic" in text or "变形" in text:
        return "Metamorphic Testing"
    if "requirements-based" in text or "基于需求" in text:
        return "Requirements-Based Testing"
    return "Equivalence Partitioning"


def _normalize_risk_score(value: Any) -> int:
    try:
        score = int(round(float(value)))
    except (TypeError, ValueError):
        score = 50
    return max(0, min(100, score))


def _normalize_test_case_risk_score(item: dict[str, Any], base_risk_score: int, test_method: str) -> int:
    explicit = item.get("risk_score")
    if explicit is not None and explicit != "":
        return _normalize_risk_score(explicit)
    adjustment = _normalize_adjustment(item.get("risk_adjustment"))
    adjustment += {
        "Decision Table Testing": 6,
        "State Transition Testing": 8,
        "Boundary Value Analysis": 4,
        "Equivalence Partitioning": 2,
    }.get(test_method, 0)
    return _normalize_risk_score(base_risk_score + adjustment)


def _normalize_adjustment(value: Any) -> int:
    try:
        return int(round(float(value)))
    except (TypeError, ValueError):
        return 0


def _sort_key_for_black_box_test(item: dict[str, Any]) -> tuple[int, int, str, str, str]:
    priority_rank = {"High": 0, "Medium": 1, "Low": 2}
    method_rank = {
        "Equivalence Partitioning": 0,
        "Boundary Value Analysis": 1,
        "Decision Table Testing": 2,
        "State Transition Testing": 3,
        "Classification Tree Method": 4,
        "Syntax Testing": 5,
        "Combinatorial Test Design Techniques": 6,
        "Cause-Effect Graphing": 7,
        "Scenario Testing": 8,
        "Random Testing": 9,
        "Metamorphic Testing": 10,
        "Requirements-Based Testing": 11,
    }
    return (
        priority_rank.get(_normalize_priority(item.get("test_priority")), 1),
        -_normalize_risk_score(item.get("risk_score")),
        str(item.get("requirement_id", "")),
        method_rank.get(_normalize_method(item.get("test_method")), 9),
        str(item.get("id", "")),
    )


def _normalize_test_level(value: Any) -> str:
    """Normalize ISTQB test level: Unit, Integration, System, Acceptance."""
    text = str(value or "").strip().lower()
    if text in {"unit", "单元"}:
        return "Unit"
    if text in {"integration", "集成"}:
        return "Integration"
    if text in {"acceptance", "uat", "验收"}:
        return "Acceptance"
    return "System"


def _normalize_test_type(value: Any) -> str:
    """Normalize ISTQB test type: Functional, Security, Performance, Usability, Reliability."""
    text = str(value or "").strip().lower()
    if text in {"security", "安全"}:
        return "Security"
    if text in {"performance", "性能"}:
        return "Performance"
    if text in {"usability", "可用性"}:
        return "Usability"
    if text in {"reliability", "可靠性"}:
        return "Reliability"
    return "Functional"


def _normalize_execution_status(value: Any) -> str:
    """Normalize execution status: Not Run, Pass, Fail, Blocked, Skipped."""
    text = str(value or "").strip().lower()
    if text in {"pass", "passed", "通过"}:
        return "Pass"
    if text in {"fail", "failed", "失败"}:
        return "Fail"
    if text in {"blocked", "阻塞"}:
        return "Blocked"
    if text in {"skip", "skipped", "跳过"}:
        return "Skipped"
    return "Not Run"
