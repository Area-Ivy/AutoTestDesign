from __future__ import annotations

import json
from dataclasses import replace
from typing import Any

from .models import RequirementInput
from .parser import load_requirements_from_csv, parse_plain_text, parse_requirements
from .regeneration import append_regeneration_instructions
from .remote_claude import RemoteClaudeConfig, ensure_remote_skills, extract_json_payload, run_remote_prompt
from .risk import score_requirement
from .id_utils import default_risk_id


REQUIREMENT_STRUCTURING_SKILL = "requirement-structuring"


def import_requirements(
    source_type: str,
    content: str,
    module: str = "General",
) -> list[RequirementInput]:
    normalized_source = str(source_type).strip().lower()
    raw_content = str(content or "").strip()
    if not raw_content:
        raise ValueError("需求内容不能为空。")

    if normalized_source == "csv":
        return load_requirements_from_csv(raw_content)
    if normalized_source == "plain_text":
        return parse_plain_text(raw_content, module=module)
    if normalized_source == "manual":
        return _parse_manual_input(raw_content, module=module)
    raise ValueError(f"不支持的需求来源类型：{source_type}")


def preview_requirement_import(
    source_type: str,
    content: str,
    module: str = "General",
) -> dict[str, Any]:
    requirements = import_requirements(source_type, content, module=module)
    parsed = parse_requirements(requirements)
    return {
        "requirements": [item.to_dict() for item in requirements],
        "preview": [item.to_dict() for item in parsed],
        "count": len(requirements),
    }


def structure_requirements_with_claude(
    requirements: list[RequirementInput],
    config: RemoteClaudeConfig,
    remote_workdir: str | None = None,
    regeneration_context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if not requirements:
        raise ValueError("没有可用于结构化的需求。")
    if not config.is_configured():
        raise RuntimeError("Remote Claude Code is not fully configured.")

    runtime_config = replace(config, remote_workdir=(remote_workdir or config.remote_workdir))
    deployed_skills = ensure_remote_skills(runtime_config, [REQUIREMENT_STRUCTURING_SKILL])
    prompt = _build_requirement_structuring_prompt(requirements, regeneration_context=regeneration_context)
    response = run_remote_prompt(prompt, runtime_config, [REQUIREMENT_STRUCTURING_SKILL])
    payload = extract_json_payload(response)

    explicit_structured_rows = payload.get("structured_requirements", [])
    if not isinstance(explicit_structured_rows, list):
        explicit_structured_rows = []
    items = payload.get("coverage_items", [])
    if not isinstance(items, list):
        items = []

    known_requirement_ids = {requirement.requirement_id for requirement in requirements}
    coverage_items = [
        _normalize_coverage_item(item, index, known_requirement_ids)
        for index, item in enumerate(items, start=1)
        if isinstance(item, dict)
    ]
    coverage_items.sort(key=_sort_key_for_coverage_item)
    structured_requirements = _build_structured_requirement_rows(
        requirements,
        coverage_items,
        explicit_structured_rows,
    )

    return {
        "structured_requirements": structured_requirements,
        "coverage_items": coverage_items,
        "deployed_skills": deployed_skills,
        "_raw_response": response,
    }


def structure_requirement_content_with_claude(
    source_type: str,
    content: str,
    module: str,
    config: RemoteClaudeConfig,
    remote_workdir: str | None = None,
    regeneration_context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    raw_content = str(content or "").strip()
    normalized_source = str(source_type or "manual").strip().lower() or "manual"
    if not raw_content:
        raise ValueError("需求内容不能为空。")
    if normalized_source not in {"csv", "plain_text", "manual"}:
        raise ValueError(f"不支持的需求来源类型：{source_type}")
    if not config.is_configured():
        raise RuntimeError("Remote Claude Code is not fully configured.")

    requirements = import_requirements(normalized_source, raw_content, module=module)
    runtime_config = replace(config, remote_workdir=(remote_workdir or config.remote_workdir))
    deployed_skills = ensure_remote_skills(runtime_config, [REQUIREMENT_STRUCTURING_SKILL])
    prompt = _build_raw_requirement_structuring_prompt(
        source_type=normalized_source,
        content=raw_content,
        module=module,
        regeneration_context=regeneration_context,
    )
    response = run_remote_prompt(prompt, runtime_config, [REQUIREMENT_STRUCTURING_SKILL])
    payload = extract_json_payload(response)

    explicit_structured_rows = payload.get("structured_requirements", [])
    if not isinstance(explicit_structured_rows, list):
        explicit_structured_rows = []
    items = payload.get("coverage_items", [])
    if not isinstance(items, list):
        items = []

    known_requirement_ids = {requirement.requirement_id for requirement in requirements}
    coverage_items = [
        _normalize_coverage_item(item, index, known_requirement_ids)
        for index, item in enumerate(items, start=1)
        if isinstance(item, dict)
    ]
    coverage_items.sort(key=_sort_key_for_coverage_item)
    structured_requirements = _build_structured_requirement_rows(
        requirements,
        coverage_items,
        explicit_structured_rows,
    )
    return {
        "structured_requirements": structured_requirements,
        "coverage_items": coverage_items,
        "deployed_skills": deployed_skills,
        "_raw_response": response,
    }


def _parse_manual_input(content: str, module: str) -> list[RequirementInput]:
    parsed = parse_plain_text(content, module=module)
    if parsed:
        for item in parsed:
            item.source = "manual"
        return parsed

    requirements: list[RequirementInput] = []
    for index, line in enumerate([item.strip() for item in content.splitlines() if item.strip()], start=1):
        title = line.split("。")[0].split(".")[0][:80] or f"Manual requirement {index}"
        requirements.append(
            RequirementInput(
                requirement_id=f"MAN-{index:03d}",
                module=module,
                title=title,
                raw_text=line,
                source="manual",
            )
        )
    return requirements


def _build_requirement_structuring_prompt(requirements: list[RequirementInput], regeneration_context: dict[str, Any] | None = None) -> str:
    payload = json.dumps([item.to_dict() for item in requirements], ensure_ascii=False, separators=(",", ":"))
    schema_blob = json.dumps(
        {
            "structured_requirements": [
                {
                    "requirement_id": "QA-FR-01",
                    "requirement": "Only authenticated users can access Q&A pages.",
                    "input_fields": "User session",
                    "conditions": "Login state",
                    "expected_action": "Allow page or redirect to login",
                }
            ]
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )
    prompt = (
        "Apply the requirement-structuring skill to process these pre-parsed requirements. "
        "Output only the structured requirement table rows. "
        f"Output schema: {schema_blob}. "
        f"Requirements: {payload}"
    )
    return append_regeneration_instructions(prompt, regeneration_context)


def _build_raw_requirement_structuring_prompt(
    source_type: str,
    content: str,
    module: str,
    regeneration_context: dict[str, Any] | None = None,
) -> str:
    payload = json.dumps({"source_type": source_type, "module": module, "content": content}, ensure_ascii=False, separators=(",", ":"))
    schema_blob = json.dumps(
        {
            "structured_requirements": [
                {
                    "requirement_id": "QA-FR-01",
                    "requirement": "Only authenticated users can access Q&A pages.",
                    "input_fields": "User session",
                    "conditions": "Login state",
                    "expected_action": "Allow page or redirect to login",
                }
            ]
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )
    prompt = (
        "Apply the requirement-structuring skill to process this raw input. "
        "Output only the structured requirement table rows. "
        f"Output schema: {schema_blob}. "
        f"Input: {payload}"
    )
    return append_regeneration_instructions(prompt, regeneration_context)


def _normalize_text_list(values: Any) -> list[str]:
    if not isinstance(values, list):
        text = str(values or "").strip()
        return [part.strip() for part in text.split("|") if part.strip()] if text else []
    normalized: list[str] = []
    for item in values:
        text = str(item).strip()
        if text:
            normalized.append(text)
    return normalized


def _normalize_priority(value: Any) -> str:
    text = str(value or "").strip().lower()
    if text in {"high", "h", "高"}:
        return "High"
    if text in {"low", "l", "低"}:
        return "Low"
    return "Medium"


def _normalize_risk_score(value: Any, fallback: int = 50) -> int:
    try:
        score = int(round(float(value)))
    except (TypeError, ValueError):
        score = fallback
    return max(0, min(100, score))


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


def _normalize_coverage_status(value: Any) -> str:
    text = str(value or "").strip().lower()
    if text in {"covered"}:
        return "Covered"
    if text in {"partially covered", "partial", "partially"}:
        return "Partially Covered"
    return "Uncovered"


def _normalize_coverage_item(
    item: dict[str, Any],
    index: int,
    known_requirement_ids: set[str] | None = None,
) -> dict[str, Any]:
    known_requirement_ids = known_requirement_ids or set()
    raw_id = str(item.get("id") or item.get("item_id") or item.get("coverage_item_id") or f"CI-REQ-{index:03d}").strip()
    requirement_id = str(item.get("requirement_id") or item.get("req_id") or "").strip()
    if not requirement_id and raw_id in known_requirement_ids:
        requirement_id = raw_id
        item_id = f"CI-{raw_id}-{index:02d}"
    else:
        item_id = raw_id or f"CI-REQ-{index:03d}"
        requirement_id = requirement_id or _infer_requirement_id(item_id, known_requirement_ids)
    risk_id = str(item.get("risk_id") or item.get("risk") or default_risk_id(requirement_id or item_id, index)).strip()
    suggested_method = item.get("suggested_test_method") or item.get("test_method") or item.get("technique") or item.get("coverage_criterion")

    return {
        "id": item_id,
        "requirement_id": requirement_id,
        "risk_id": risk_id,
        "test_point": str(item.get("test_point") or item.get("requirement_description") or item.get("raw_text") or item.get("description") or "").strip()[:200],
        "coverage_dimension": str(item.get("coverage_dimension") or item.get("item_type") or item.get("coverage_type") or "").strip(),
        "risk_score": _normalize_risk_score(item.get("risk_score")),
        "suggested_test_method": _normalize_method(suggested_method),
        "test_priority": _normalize_priority(item.get("test_priority")),
        "coverage_status": _normalize_coverage_status(item.get("coverage_status")),
        "linked_test_cases": _normalize_text_list(item.get("linked_test_cases")),
        "coverage_criterion": _normalize_method(item.get("coverage_criterion") or suggested_method),
        "target_coverage_level": str(item.get("target_coverage_level", "")).strip(),
        "parent_item_id": str(item.get("parent_item_id", "")).strip(),
    }


def _sort_key_for_coverage_item(item: dict[str, Any]) -> tuple[int, int, str, str]:
    priority_rank = {"High": 0, "Medium": 1, "Low": 2}
    priority = _normalize_priority(item.get("test_priority"))
    return (
        priority_rank.get(priority, 1),
        -_normalize_risk_score(item.get("risk_score")),
        str(item.get("requirement_id", "")),
        str(item.get("id", "")),
    )


def _infer_requirement_id(item_id: str, known_requirement_ids: set[str]) -> str:
    for requirement_id in sorted(known_requirement_ids, key=len, reverse=True):
        if item_id == requirement_id or item_id.startswith(f"{requirement_id}-") or item_id.startswith(f"CI-{requirement_id}-"):
            return requirement_id
    return ""


def _build_structured_requirement_rows(
    requirements: list[RequirementInput],
    coverage_items: list[dict[str, Any]],
    explicit_rows: Any,
) -> list[dict[str, Any]]:
    if isinstance(explicit_rows, list) and explicit_rows:
        return [
            _normalize_structured_requirement_row(item, index)
            for index, item in enumerate(explicit_rows, start=1)
            if isinstance(item, dict)
        ]

    coverage_by_requirement: dict[str, list[dict[str, Any]]] = {}
    for item in coverage_items:
        requirement_id = str(item.get("requirement_id", "")).strip()
        if requirement_id:
            coverage_by_requirement.setdefault(requirement_id, []).append(item)

    rows: list[dict[str, Any]] = []
    for requirement in requirements:
        row = _structured_row_from_requirement(requirement)
        linked_coverage = coverage_by_requirement.get(requirement.requirement_id, [])
        if linked_coverage:
            row["risk_id"] = linked_coverage[0].get("risk_id") or row["risk_id"]
            row["risk_score"] = max(_normalize_risk_score(item.get("risk_score")) for item in linked_coverage)
            row["test_priority"] = _highest_priority(item.get("test_priority") for item in linked_coverage)
            row["residual_risk"] = _derive_residual_risk(row["test_priority"])
        rows.append(row)
    return rows


def _structured_row_from_requirement(requirement: RequirementInput) -> dict[str, Any]:
    parsed = parse_requirements([requirement])[0]
    risk = score_requirement(requirement)
    input_fields = [item.name for item in parsed.coverage_items if item.item_type == "Input Field"]
    data_ranges = [item.data_range for item in parsed.coverage_items if item.data_range]
    conditions = [item.description for item in parsed.coverage_items if item.item_type == "Condition"]
    expected_actions = [item.description for item in parsed.coverage_items if item.item_type == "Expected Action"]
    return {
        "requirement_id": requirement.requirement_id,
        "requirement": requirement.raw_text,
        "expected_action": " | ".join(_unique_texts(expected_actions)),
        "id": requirement.requirement_id,
        "requirement_description": requirement.raw_text,
        "input_fields": _unique_texts(input_fields),
        "data_ranges": _unique_texts(data_ranges),
        "conditions": _unique_texts(conditions),
        "expected_actions": _unique_texts(expected_actions),
        "risk_id": default_risk_id(requirement.requirement_id),
        "risk_score": int(round(risk.total_score)),
        "test_priority": risk.priority,
        "risk_category": risk.risk_category,
        "risk_rationale": risk.rationale,
        "residual_risk": risk.residual_risk,
        "version": requirement.version,
        "business_priority": requirement.business_priority,
    }


def _normalize_structured_requirement_row(item: dict[str, Any], index: int) -> dict[str, Any]:
    requirement_id = str(item.get("requirement_id") or item.get("id") or item.get("req_id") or f"REQ-{index:03d}").strip()
    requirement = str(
        item.get("requirement")
        or item.get("requirement_description")
        or item.get("raw_text")
        or item.get("description")
        or item.get("title")
        or ""
    ).strip()
    expected_action = str(item.get("expected_action") or item.get("expected_actions") or "").strip()
    priority = _normalize_priority(item.get("test_priority") or item.get("priority"))
    return {
        "requirement_id": requirement_id,
        "requirement": requirement,
        "expected_action": expected_action,
        "id": requirement_id,
        "requirement_description": requirement,
        "input_fields": _normalize_text_list(item.get("input_fields")),
        "data_ranges": _normalize_text_list(item.get("data_ranges")),
        "conditions": _normalize_text_list(item.get("conditions")),
        "expected_actions": _normalize_text_list(item.get("expected_actions") or expected_action),
        "risk_id": str(item.get("risk_id") or default_risk_id(requirement_id, index)).strip(),
        "risk_score": _normalize_risk_score(item.get("risk_score")),
        "test_priority": priority,
        "risk_category": str(item.get("risk_category") or "Functional").strip(),
        "risk_rationale": str(item.get("risk_rationale") or item.get("rationale") or "").strip(),
        "residual_risk": str(item.get("residual_risk") or _derive_residual_risk(priority)).strip(),
        "version": str(item.get("version") or "1.0").strip(),
        "business_priority": str(item.get("business_priority") or "Medium").strip(),
    }


def _highest_priority(values: Any) -> str:
    rank = {"High": 0, "Medium": 1, "Low": 2}
    normalized = [_normalize_priority(value) for value in values]
    return min(normalized or ["Medium"], key=lambda value: rank.get(value, 1))


def _derive_residual_risk(priority: str) -> str:
    if priority == "High":
        return "Medium - High-priority tests reduce but may not eliminate risk."
    if priority == "Low":
        return "Minimal - Low-priority scenarios leave limited residual risk."
    return "Low - Main scenarios are covered; residual risk is acceptable after testing."


def _unique_texts(values: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for value in values:
        text = str(value or "").strip()
        key = text.lower()
        if text and key not in seen:
            seen.add(key)
            result.append(text)
    return result
