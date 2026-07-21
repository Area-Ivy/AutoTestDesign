from __future__ import annotations

import json
from dataclasses import replace
from typing import Any

from .regeneration import append_regeneration_instructions
from .remote_claude import (
    JSON_OUTPUT_END,
    JSON_OUTPUT_START,
    RemoteClaudeConfig,
    ensure_remote_skills,
    extract_json_payload,
    run_remote_prompt,
)


COVERAGE_GENERATION_SKILL = "coverage-item-generation"


def identify_coverage_items_with_claude(
    black_box_test_cases: list[dict[str, Any]],
    config: RemoteClaudeConfig,
    structured_requirements: list[dict[str, Any]] | None = None,
    risk_analysis: list[dict[str, Any]] | None = None,
    remote_workdir: str | None = None,
    regeneration_context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if not black_box_test_cases:
        raise ValueError("没有可用于识别覆盖项的黑盒测试用例。")
    if not config.is_configured():
        raise RuntimeError("Remote Claude Code is not fully configured.")

    normalized_cases = [
        _normalize_black_box_case_input(item, index)
        for index, item in enumerate(black_box_test_cases, start=1)
        if isinstance(item, dict)
    ]
    if not normalized_cases:
        raise ValueError("黑盒测试用例为空，无法识别覆盖项。")

    runtime_config = replace(config, remote_workdir=(remote_workdir or config.remote_workdir))
    deployed_skills = ensure_remote_skills(runtime_config, [COVERAGE_GENERATION_SKILL])
    prompt = _build_coverage_generation_prompt(
        normalized_cases,
        structured_requirements or [],
        risk_analysis or [],
        regeneration_context=regeneration_context,
    )
    response = run_remote_prompt(prompt, runtime_config, [COVERAGE_GENERATION_SKILL])
    try:
        payload = extract_json_payload(response)
    except ValueError as error:
        if not _should_retry_for_json_error(error):
            raise
        retry_prompt = _build_coverage_generation_retry_prompt(
            normalized_cases,
            structured_requirements or [],
            risk_analysis or [],
            response,
            str(error),
            regeneration_context=regeneration_context,
        )
        response = run_remote_prompt(retry_prompt, runtime_config, [COVERAGE_GENERATION_SKILL])
        payload = extract_json_payload(response)

    items = payload.get("coverage_items", [])
    mappings = payload.get("coverage_mappings", [])
    if not isinstance(items, list):
        raise ValueError("远端覆盖项结果格式无效：coverage_items 必须是数组。")
    if not isinstance(mappings, list):
        raise ValueError("远端覆盖项结果格式无效：coverage_mappings 必须是数组。")

    coverage_items = [
        _normalize_coverage_item(item, index)
        for index, item in enumerate(items, start=1)
        if isinstance(item, dict)
    ]
    coverage_items.sort(key=_sort_key_for_coverage_item)
    valid_case_ids = {case["case_id"] for case in normalized_cases if case.get("case_id")}
    mappings_by_id = {
        row["coverage_id"]: row
        for row in (
            _normalize_coverage_mapping(item, index)
            for index, item in enumerate(mappings, start=1)
            if isinstance(item, dict)
        )
        if row["coverage_id"]
    }
    coverage_mappings = [
        mappings_by_id.get(item["coverage_id"]) or _mapping_from_coverage_item(item)
        for item in coverage_items
    ]
    _sync_coverage_items_with_mappings(coverage_items, coverage_mappings)
    _validate_coverage_mapping_sources(coverage_items, coverage_mappings, valid_case_ids)
    returned_cases = payload.get("black_box_test_cases")
    clean_cases = [
        _normalize_black_box_case_input(item, index)
        for index, item in enumerate(returned_cases if isinstance(returned_cases, list) else normalized_cases, start=1)
        if isinstance(item, dict)
    ]
    return {
        "coverage_items": coverage_items,
        "coverage_mappings": coverage_mappings,
        "black_box_test_cases": clean_cases,
        "deployed_skills": deployed_skills,
        "_raw_response": response,
    }


def generate_coverage_items_with_claude(
    structured_requirements: list[dict[str, Any]],
    config: RemoteClaudeConfig,
    risk_analysis: list[dict[str, Any]] | None = None,
    remote_workdir: str | None = None,
    regeneration_context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if not structured_requirements:
        raise ValueError("没有可用于生成覆盖项的结构化需求。")
    if not config.is_configured():
        raise RuntimeError("Remote Claude Code is not fully configured.")

    normalized_requirements = [
        _normalize_structured_requirement_input(item, index)
        for index, item in enumerate(structured_requirements, start=1)
        if isinstance(item, dict)
    ]
    if not normalized_requirements:
        raise ValueError("结构化需求为空，无法生成覆盖项。")

    runtime_config = replace(config, remote_workdir=(remote_workdir or config.remote_workdir))
    deployed_skills = ensure_remote_skills(runtime_config, [COVERAGE_GENERATION_SKILL])
    prompt = _build_legacy_coverage_generation_prompt(normalized_requirements, risk_analysis or [], regeneration_context=regeneration_context)
    response = run_remote_prompt(prompt, runtime_config, [COVERAGE_GENERATION_SKILL])
    try:
        payload = extract_json_payload(response)
    except ValueError as error:
        if not _should_retry_for_json_error(error):
            raise
        retry_prompt = _build_legacy_coverage_generation_retry_prompt(
            normalized_requirements,
            risk_analysis or [],
            response,
            str(error),
            regeneration_context=regeneration_context,
        )
        response = run_remote_prompt(retry_prompt, runtime_config, [COVERAGE_GENERATION_SKILL])
        payload = extract_json_payload(response)
    items = payload.get("coverage_items", [])
    if not isinstance(items, list):
        raise ValueError("远端覆盖项结果格式无效：coverage_items 必须是数组。")

    coverage_items = [
        _normalize_coverage_item(item, index)
        for index, item in enumerate(items, start=1)
        if isinstance(item, dict)
    ]
    coverage_items.sort(key=_sort_key_for_coverage_item)
    return {
        "coverage_items": coverage_items,
        "deployed_skills": deployed_skills,
        "_raw_response": response,
    }


def _normalize_structured_requirement_input(item: dict[str, Any], index: int) -> dict[str, Any]:
    requirement_id = str(item.get("requirement_id") or item.get("id") or item.get("req_id") or f"REQ-{index:03d}").strip() or f"REQ-{index:03d}"
    return {
        "id": requirement_id,
        "risk_id": str(item.get("risk_id", "")).strip(),
        "requirement_description": str(item.get("requirement") or item.get("requirement_description") or item.get("raw_text") or item.get("description") or item.get("title") or "").strip(),
        "input_fields": _normalize_text_array(item.get("input_fields")),
        "data_ranges": _normalize_text_array(item.get("data_ranges")),
        "conditions": _normalize_text_array(item.get("conditions")),
        "expected_actions": _normalize_text_array(item.get("expected_action") or item.get("expected_actions")),
        "risk_score": _normalize_risk_score(item.get("risk_score")),
        "test_priority": _normalize_priority(item.get("test_priority") or item.get("priority")),
    }


def _normalize_black_box_case_input(item: dict[str, Any], index: int) -> dict[str, Any]:
    case_id = str(item.get("case_id") or item.get("id") or item.get("test_id") or item.get("test_case_id") or f"TC-{index:03d}").strip() or f"TC-{index:03d}"
    return {
        "case_id": case_id,
        "case_name": str(item.get("case_name") or item.get("title") or item.get("name") or "").strip(),
        "req": str(item.get("req") or item.get("requirement_id") or item.get("req_id") or "").strip(),
        "risk": str(item.get("risk") or item.get("risk_id") or "").strip(),
        "technique": _normalize_method(item.get("technique") or item.get("test_method") or item.get("method")),
        "priority": _normalize_priority(item.get("priority") or item.get("test_priority")),
        "input": " | ".join(_normalize_text_array(item.get("input") or item.get("test_data"))),
        "expected_result": str(item.get("expected_result") or item.get("expected") or "").strip(),
        "id": case_id,
        "requirement_id": str(item.get("req") or item.get("requirement_id") or item.get("req_id") or "").strip(),
        "risk_id": str(item.get("risk") or item.get("risk_id") or "").strip(),
        "test_method": _normalize_method(item.get("technique") or item.get("test_method") or item.get("method")),
        "title": str(item.get("case_name") or item.get("title") or item.get("name") or "").strip(),
        "test_priority": _normalize_priority(item.get("priority") or item.get("test_priority")),
    }


def _build_coverage_generation_prompt(
    black_box_test_cases: list[dict[str, Any]],
    structured_requirements: list[dict[str, Any]] | None = None,
    risk_analysis: list[dict[str, Any]] | None = None,
    regeneration_context: dict[str, Any] | None = None,
) -> str:
    return _build_coverage_generation_prompt_with_prefix("", black_box_test_cases, structured_requirements or [], risk_analysis or [], regeneration_context=regeneration_context)


def _build_coverage_generation_retry_prompt(
    black_box_test_cases: list[dict[str, Any]],
    structured_requirements: list[dict[str, Any]],
    risk_analysis: list[dict[str, Any]],
    previous_response: str,
    error_message: str,
    regeneration_context: dict[str, Any] | None = None,
) -> str:
    response_tail = previous_response.strip()[-1200:]
    prefix = (
        "Your previous response could not be parsed as the required JSON object.\n"
        f"Parsing error: {error_message}\n"
        "Previous response tail:\n"
        f"{response_tail}\n\n"
        "Retry now. Return exactly one JSON object wrapped between "
        f"{JSON_OUTPUT_START} and {JSON_OUTPUT_END}.\n"
        "Do not include analysis, prose, markdown fences, bullet lists, or any text outside those markers.\n"
        "The root object must contain only coverage_items, coverage_mappings, and optionally black_box_test_cases.\n\n"
    )
    return _build_coverage_generation_prompt_with_prefix(prefix, black_box_test_cases, structured_requirements, risk_analysis, regeneration_context=regeneration_context)


def _build_coverage_generation_prompt_with_prefix(
    prefix: str,
    black_box_test_cases: list[dict[str, Any]],
    structured_requirements: list[dict[str, Any]],
    risk_analysis: list[dict[str, Any]],
    regeneration_context: dict[str, Any] | None = None,
) -> str:
    payload = json.dumps(
        {
            "black_box_test_cases": black_box_test_cases,
            "structured_requirements": structured_requirements,
            "risk_analysis": risk_analysis,
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )
    schema_blob = json.dumps(
        {
            "coverage_items": [
                {
                    "coverage_id": "CI-001",
                    "coverage_item": "Authentication required for Q&A list/detail/create/vote pages",
                    "coverage_label": "DT-001",
                    "method": "Decision Table Testing",
                    "requirement": "QA-FR-01",
                    "risk": "QA-R-001",
                    "source_test_case_ids": ["TC-BB-003"],
                    "coverage_dimension": "Access decision table",
                    "coverage_status": "Covered",
                }
            ],
            "coverage_mappings": [
                {
                    "coverage_id": "CI-001",
                    "coverage_label": "DT-001",
                    "test_case_ids": ["TC-BB-003"],
                    "technique": "Decision Table Testing",
                    "coverage_status": "Covered",
                }
            ]
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )
    prompt = (
        prefix
        + "Apply the coverage-item-generation skill as Coverage Identification after black-box test generation.\n"
        "Return the final answer in this exact stdout shape:\n"
        f"{JSON_OUTPUT_START}\n"
        "{...valid JSON object...}\n"
        f"{JSON_OUTPUT_END}\n"
        "The JSON root object must contain coverage_items and coverage_mappings. It may echo black_box_test_cases only without coverage fields.\n"
        "Do not output summaries, item counts, markdown tables, bullets, rationales, or verification notes.\n"
        "Each coverage item and mapping must contain the fields shown in the output schema.\n"
        "Identify atomic coverage items from black_box_test_cases. Do not require coverage IDs inside black_box_test_cases.\n"
        "Use coverage_label prefixes EP, BV, and DT according to the black-box technique.\n"
        "If you need to check completeness, do that internally and then print only the marked JSON object.\n"
        f"Output schema: {schema_blob}.\n"
        f"Input JSON: {payload}"
    )
    return append_regeneration_instructions(prompt, regeneration_context)


def _build_legacy_coverage_generation_prompt(
    structured_requirements: list[dict[str, Any]],
    risk_analysis: list[dict[str, Any]] | None = None,
    regeneration_context: dict[str, Any] | None = None,
) -> str:
    return _build_legacy_coverage_generation_prompt_with_prefix("", structured_requirements, risk_analysis or [], regeneration_context=regeneration_context)


def _build_legacy_coverage_generation_retry_prompt(
    structured_requirements: list[dict[str, Any]],
    risk_analysis: list[dict[str, Any]],
    previous_response: str,
    error_message: str,
    regeneration_context: dict[str, Any] | None = None,
) -> str:
    response_tail = previous_response.strip()[-1200:]
    prefix = (
        "Your previous response could not be parsed as the required JSON object.\n"
        f"Parsing error: {error_message}\n"
        "Previous response tail:\n"
        f"{response_tail}\n\n"
        "Retry now. Return exactly one JSON object wrapped between "
        f"{JSON_OUTPUT_START} and {JSON_OUTPUT_END}.\n"
        "Do not include analysis, prose, markdown fences, bullet lists, or any text outside those markers.\n"
        "The root object must contain only coverage_items.\n\n"
    )
    return _build_legacy_coverage_generation_prompt_with_prefix(prefix, structured_requirements, risk_analysis, regeneration_context=regeneration_context)


def _build_legacy_coverage_generation_prompt_with_prefix(
    prefix: str,
    structured_requirements: list[dict[str, Any]],
    risk_analysis: list[dict[str, Any]],
    regeneration_context: dict[str, Any] | None = None,
) -> str:
    payload = json.dumps(
        {"structured_requirements": structured_requirements, "risk_analysis": risk_analysis},
        ensure_ascii=False,
        separators=(",", ":"),
    )
    schema_blob = json.dumps(
        {
            "coverage_items": [
                {
                    "coverage_id": "CI-001",
                    "coverage_item": "Authentication required for Q&A list/detail/create/vote pages",
                    "coverage_label": "DT-001",
                    "method": "Decision Table Testing",
                    "requirement": "QA-FR-01",
                    "risk": "QA-R-001",
                }
            ]
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )
    prompt = (
        prefix
        + "Apply the legacy coverage-item-generation skill to these structured requirements.\n"
        "Return the final answer in this exact stdout shape:\n"
        f"{JSON_OUTPUT_START}\n"
        "{...valid JSON object...}\n"
        f"{JSON_OUTPUT_END}\n"
        "The JSON root object must contain only the key coverage_items.\n"
        "Do not output summaries, item counts, markdown tables, bullets, rationales, or verification notes.\n"
        f"Output schema: {schema_blob}.\n"
        f"Input JSON: {payload}"
    )
    return append_regeneration_instructions(prompt, regeneration_context)


def _normalize_coverage_item(item: dict[str, Any], index: int) -> dict[str, Any]:
    requirement_id = str(item.get("requirement") or item.get("requirement_id") or item.get("req_id") or "").strip()
    item_id = str(item.get("coverage_id") or item.get("id") or item.get("item_id") or item.get("coverage_item_id") or f"CI-{index:03d}").strip() or f"CI-{index:03d}"
    requirement_risk_score = _normalize_risk_score(item.get("requirement_risk_score") or item.get("base_risk_score"))
    suggested_method = item.get("method") or item.get("suggested_test_method") or item.get("test_method") or item.get("technique") or item.get("coverage_criterion")
    test_point = str(item.get("coverage_item") or item.get("test_point") or item.get("description") or item.get("requirement_description") or "").strip()
    method = _normalize_method(suggested_method)
    source_test_case_ids = _normalize_text_array(item.get("source_test_case_ids") or item.get("linked_test_cases") or item.get("test_case_ids"))
    return {
        "coverage_id": item_id,
        "coverage_label": str(item.get("coverage_label") or _default_coverage_label(method, index)).strip(),
        "coverage_item": test_point,
        "method": method,
        "requirement": requirement_id,
        "risk": str(item.get("risk") or item.get("risk_id") or "").strip(),
        "source_test_case_ids": source_test_case_ids,
        "coverage_dimension": str(item.get("coverage_dimension") or item.get("item_type") or item.get("coverage_type") or _default_coverage_dimension(method)).strip(),
        "coverage_status": _normalize_coverage_status(item.get("coverage_status") or ("Covered" if source_test_case_ids else "")),
        # Legacy aliases retained for existing pages/export helpers.
        "id": item_id,
        "requirement_id": requirement_id,
        "risk_id": str(item.get("risk_id") or item.get("risk") or "").strip(),
        "test_point": test_point,
        "risk_score": _normalize_coverage_item_risk_score(item, requirement_risk_score),
        "suggested_test_method": method,
        "test_priority": _normalize_priority(item.get("test_priority") or item.get("priority")),
        "linked_test_cases": source_test_case_ids,
        "coverage_criterion": _normalize_method(item.get("coverage_criterion") or suggested_method),
        "target_coverage_level": str(item.get("target_coverage_level", "")).strip(),
        "parent_item_id": str(item.get("parent_item_id", "")).strip(),
    }


def _normalize_coverage_mapping(item: dict[str, Any], index: int) -> dict[str, Any]:
    coverage_id = str(item.get("coverage_id") or item.get("id") or item.get("coverage_item_id") or f"CI-{index:03d}").strip()
    technique = _normalize_method(item.get("technique") or item.get("method") or item.get("test_method"))
    return {
        "coverage_id": coverage_id,
        "coverage_label": str(item.get("coverage_label") or _default_coverage_label(technique, index)).strip(),
        "test_case_ids": _normalize_text_array(item.get("test_case_ids") or item.get("source_test_case_ids")),
        "technique": technique,
        "coverage_status": _normalize_coverage_status(item.get("coverage_status") or "Covered"),
    }


def _mapping_from_coverage_item(item: dict[str, Any]) -> dict[str, Any]:
    return {
        "coverage_id": item["coverage_id"],
        "coverage_label": item["coverage_label"],
        "test_case_ids": list(item.get("source_test_case_ids") or []),
        "technique": item["method"],
        "coverage_status": item["coverage_status"],
    }


def _sync_coverage_items_with_mappings(
    coverage_items: list[dict[str, Any]],
    coverage_mappings: list[dict[str, Any]],
) -> None:
    mappings_by_id = {
        str(mapping.get("coverage_id") or "").strip(): mapping
        for mapping in coverage_mappings
        if str(mapping.get("coverage_id") or "").strip()
    }
    for item in coverage_items:
        coverage_id = str(item.get("coverage_id") or "").strip()
        mapping = mappings_by_id.get(coverage_id)
        if not mapping:
            continue
        mapped_ids = _normalize_text_array(mapping.get("test_case_ids"))
        item_ids = _normalize_text_array(item.get("source_test_case_ids") or item.get("linked_test_cases"))
        if mapped_ids and not item_ids:
            item["source_test_case_ids"] = mapped_ids
            item["linked_test_cases"] = mapped_ids
        elif item_ids and not mapped_ids:
            mapping["test_case_ids"] = item_ids


def _validate_coverage_mapping_sources(
    coverage_items: list[dict[str, Any]],
    coverage_mappings: list[dict[str, Any]],
    valid_case_ids: set[str],
) -> None:
    if not valid_case_ids:
        return

    missing_coverage_ids: list[str] = []
    unknown_pairs: list[str] = []
    mapping_by_id = {
        str(mapping.get("coverage_id") or "").strip(): mapping
        for mapping in coverage_mappings
        if str(mapping.get("coverage_id") or "").strip()
    }

    for item in coverage_items:
        coverage_id = str(item.get("coverage_id") or item.get("id") or "").strip()
        source_ids = _normalize_text_array(item.get("source_test_case_ids") or item.get("linked_test_cases"))
        mapping = mapping_by_id.get(coverage_id, {})
        mapped_ids = _normalize_text_array(mapping.get("test_case_ids"))
        combined_ids = _dedupe_texts([*source_ids, *mapped_ids])
        if not combined_ids:
            missing_coverage_ids.append(coverage_id or "<missing coverage_id>")
            continue
        for source_id in combined_ids:
            if source_id not in valid_case_ids:
                unknown_pairs.append(f"{coverage_id or '<missing coverage_id>'}:{source_id}")

    if missing_coverage_ids:
        raise ValueError(
            "Remote coverage result must map every coverage item to at least one source black-box case ID: "
            + ", ".join(missing_coverage_ids[:10])
        )
    if unknown_pairs:
        raise ValueError(
            "Remote coverage result contains source test case IDs that were not present in black-box input: "
            + ", ".join(unknown_pairs[:10])
        )


def _dedupe_texts(values: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for value in values:
        text = str(value or "").strip()
        if text and text not in seen:
            seen.add(text)
            result.append(text)
    return result


def _normalize_text_array(value: Any) -> list[str]:
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    text = str(value or "").strip()
    if not text:
        return []
    return [part.strip() for part in text.split("|") if part.strip()]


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


def _default_coverage_label(method: str, index: int) -> str:
    normalized = _normalize_method(method)
    if normalized == "Boundary Value Analysis":
        prefix = "BV"
    elif normalized == "Decision Table Testing":
        prefix = "DT"
    else:
        prefix = "EP"
    return f"{prefix}-{index:03d}"


def _default_coverage_dimension(method: str) -> str:
    normalized = _normalize_method(method)
    if normalized == "Boundary Value Analysis":
        return "Boundary Value"
    if normalized == "Decision Table Testing":
        return "Decision Rule"
    return "Equivalence Class"


def _normalize_coverage_status(value: Any) -> str:
    text = str(value or "").strip().lower()
    if text in {"covered"}:
        return "Covered"
    if text in {"partially covered", "partial", "partially"}:
        return "Partially Covered"
    return "Uncovered"


def _normalize_risk_score(value: Any) -> int:
    try:
        score = int(round(float(value)))
    except (TypeError, ValueError):
        score = 50
    return max(0, min(100, score))


def _normalize_coverage_item_risk_score(item: dict[str, Any], requirement_risk_score: int) -> int:
    explicit = item.get("risk_score")
    if explicit is not None and explicit != "":
        return _normalize_risk_score(explicit)
    adjustment = _normalize_adjustment(item.get("risk_adjustment"))
    return _normalize_risk_score(requirement_risk_score + adjustment)


def _normalize_adjustment(value: Any) -> int:
    try:
        return int(round(float(value)))
    except (TypeError, ValueError):
        return 0


def _sort_key_for_coverage_item(item: dict[str, Any]) -> tuple[int, int, str, str]:
    priority_rank = {"High": 0, "Medium": 1, "Low": 2}
    priority = _normalize_priority(item.get("test_priority"))
    return (
        priority_rank.get(priority, 1),
        -_normalize_risk_score(item.get("risk_score")),
        str(item.get("requirement_id", "")),
        str(item.get("id", "")),
    )


def _should_retry_for_json_error(error: ValueError) -> bool:
    message = str(error)
    return "valid JSON object" in message or "marked payload was not valid JSON" in message
