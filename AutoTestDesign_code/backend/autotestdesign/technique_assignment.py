from __future__ import annotations

import json
from dataclasses import replace
from typing import Any

from .regeneration import append_regeneration_instructions
from .remote_claude import RemoteClaudeConfig, ensure_remote_skills, extract_json_payload, run_remote_prompt


TECHNIQUE_ASSIGNMENT_SKILL = "technique-assignment"

ISO_TECHNIQUES = [
    "Equivalence Partitioning",
    "Boundary Value Analysis",
    "Decision Table Testing",
    "State Transition Testing",
    "Classification Tree Method",
    "Cause-Effect Graphing",
    "Combinatorial Test Design",
    "Scenario Testing",
    "Random Testing",
    "Syntax Testing",
    "Requirements-Based Testing",
]


def assign_techniques_with_claude(
    coverage_items: list[dict[str, Any]],
    config: RemoteClaudeConfig,
    remote_workdir: str | None = None,
    regeneration_context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if not coverage_items:
        raise ValueError("没有可用于分配测试技术的覆盖项。")
    if not config.is_configured():
        raise RuntimeError("Remote Claude Code is not fully configured.")

    runtime_config = replace(config, remote_workdir=(remote_workdir or config.remote_workdir))
    deployed_skills = ensure_remote_skills(runtime_config, [TECHNIQUE_ASSIGNMENT_SKILL])

    slim_items = [
        {
            "coverage_id": item.get("coverage_id") or item.get("id", ""),
            "coverage_item": item.get("coverage_item") or item.get("test_point", ""),
            "method": item.get("method") or item.get("suggested_test_method", ""),
            "requirement": item.get("requirement") or item.get("requirement_id", ""),
            "risk": item.get("risk") or item.get("risk_id", ""),
            "coverage_dimension": item.get("coverage_dimension", ""),
            "risk_score": item.get("risk_score", ""),
            "test_priority": item.get("test_priority", ""),
        }
        for item in coverage_items
    ]

    prompt = _build_technique_assignment_prompt(slim_items, regeneration_context=regeneration_context)
    response = run_remote_prompt(prompt, runtime_config, [TECHNIQUE_ASSIGNMENT_SKILL])
    payload = extract_json_payload(response)

    assignments = payload.get("coverage_strategies") or payload.get("technique_assignments", [])
    if not isinstance(assignments, list):
        raise ValueError("远端技术分配结果格式无效：coverage_strategies 必须是数组。")

    normalized = [
        _normalize_assignment(item, index)
        for index, item in enumerate(assignments, start=1)
        if isinstance(item, dict)
    ]

    return {
        "coverage_strategies": normalized,
        "technique_assignments": normalized,
        "deployed_skills": deployed_skills,
        "_raw_response": response,
    }


def _build_technique_assignment_prompt(items: list[dict[str, Any]], regeneration_context: dict[str, Any] | None = None) -> str:
    payload = json.dumps(items, ensure_ascii=False, separators=(",", ":"))
    schema_blob = json.dumps(
        {
            "coverage_strategies": [
                {
                    "coverage_id": "CI-001",
                    "requirement": "QA-FR-01",
                    "risk": "QA-R-001",
                    "coverage_point": "Authentication required for Q&A list/detail/create/vote pages",
                    "selected_method": "Decision Table Testing",
                    "criterion": "Decision Table Testing",
                    "target_coverage_level": "Cover all material condition/action combinations",
                }
            ]
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )
    prompt = (
        "Apply the technique-assignment skill to these coverage items. "
        "Assign the single best test strategy for each coverage item. "
        f"Output schema: {schema_blob}. "
        f"Coverage items: {payload}"
    )
    return append_regeneration_instructions(prompt, regeneration_context)


def _normalize_assignment(item: dict[str, Any], index: int) -> dict[str, Any]:
    selected_method = _normalize_single_technique(item.get("selected_method") or item.get("criterion") or item.get("techniques") or item.get("method"))
    coverage_item_id = str(item.get("coverage_id") or item.get("coverage_item_id") or item.get("id") or f"CI-{index:03d}").strip()
    requirement_id = str(item.get("requirement") or item.get("requirement_id") or "").strip()
    risk_id = str(item.get("risk") or item.get("risk_id") or "").strip()
    coverage_point = str(item.get("coverage_point") or item.get("coverage_item") or item.get("test_point") or "").strip()
    return {
        "coverage_id": coverage_item_id,
        "requirement": requirement_id,
        "risk": risk_id,
        "coverage_point": coverage_point,
        "selected_method": selected_method,
        "criterion": _normalize_single_technique(item.get("criterion") or selected_method),
        "target_coverage_level": str(item.get("target_coverage_level") or "At least one generated and reviewed test case covers this coverage item.").strip(),
        # Legacy aliases retained for existing pages/export helpers.
        "coverage_item_id": coverage_item_id,
        "requirement_id": requirement_id,
        "risk_id": risk_id,
        "selected_methods": [selected_method],
        "suggested_test_method": selected_method,
        "coverage_criterion": _normalize_single_technique(item.get("criterion") or selected_method),
        "techniques": [selected_method],
    }


def _normalize_technique_list(values: Any) -> list[str]:
    if not isinstance(values, list):
        return ["Requirements-Based Testing"]
    result: list[str] = []
    seen: set[str] = set()
    for value in values:
        text = str(value).strip()
        if text and text not in seen and text in ISO_TECHNIQUES:
            seen.add(text)
            result.append(text)
    if not result:
        result.append("Requirements-Based Testing")
    return result


def _normalize_single_technique(value: Any) -> str:
    if isinstance(value, list):
        values = _normalize_technique_list(value)
        return values[0] if values else "Requirements-Based Testing"
    text = str(value or "").strip()
    if text in ISO_TECHNIQUES:
        return text
    lowered = text.lower()
    for technique in ISO_TECHNIQUES:
        if technique.lower() in lowered:
            return technique
    if "boundary" in lowered or "边界" in lowered:
        return "Boundary Value Analysis"
    if "decision" in lowered or "决策" in lowered:
        return "Decision Table Testing"
    if "state" in lowered or "状态" in lowered:
        return "State Transition Testing"
    if "scenario" in lowered or "场景" in lowered:
        return "Scenario Testing"
    return "Requirements-Based Testing"
