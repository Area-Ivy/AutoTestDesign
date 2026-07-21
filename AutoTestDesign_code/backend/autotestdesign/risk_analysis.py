from __future__ import annotations

import json
from dataclasses import replace
from typing import Any

from .id_utils import default_risk_id
from .regeneration import append_regeneration_instructions
from .remote_claude import RemoteClaudeConfig, ensure_remote_skills, extract_json_payload, run_remote_prompt
from .workflow_service import score_requirement_rows


RISK_ANALYSIS_SKILL = "risk-prioritization"


def analyze_risks_with_claude(
    structured_requirements: list[dict[str, Any]],
    config: RemoteClaudeConfig,
    remote_workdir: str | None = None,
    regeneration_context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if not structured_requirements:
        raise ValueError("没有可用于风险分析的结构化需求。")
    if not config.is_configured():
        raise RuntimeError("Remote Claude Code is not fully configured.")

    normalized_requirements = [
        _normalize_structured_requirement_input(item, index)
        for index, item in enumerate(structured_requirements, start=1)
        if isinstance(item, dict)
    ]
    if not normalized_requirements:
        raise ValueError("结构化需求为空，无法进行风险分析。")

    runtime_config = replace(config, remote_workdir=(remote_workdir or config.remote_workdir))
    deployed_skills = ensure_remote_skills(runtime_config, [RISK_ANALYSIS_SKILL])
    response = run_remote_prompt(_build_risk_analysis_prompt(normalized_requirements, regeneration_context=regeneration_context), runtime_config, [RISK_ANALYSIS_SKILL])
    payload = extract_json_payload(response)
    items = payload.get("risk_analysis") or payload.get("risk_rows") or payload.get("requirement_risk_scores") or []
    if not isinstance(items, list):
        raise ValueError("远端风险分析结果格式无效：risk_analysis 必须是数组。")

    risk_analysis = [
        _normalize_risk_row(item, index)
        for index, item in enumerate(items, start=1)
        if isinstance(item, dict)
    ]
    return {
        "risk_analysis": risk_analysis,
        "deployed_skills": deployed_skills,
        "_raw_response": response,
    }


def _normalize_structured_requirement_input(item: dict[str, Any], index: int) -> dict[str, Any]:
    requirement_id = str(item.get("requirement_id") or item.get("id") or f"REQ-{index:03d}").strip() or f"REQ-{index:03d}"
    return {
        "requirement_id": requirement_id,
        "requirement": str(item.get("requirement") or item.get("requirement_description") or item.get("raw_text") or "").strip(),
        "input_fields": _stringify(item.get("input_fields")),
        "conditions": _stringify(item.get("conditions")),
        "expected_action": str(item.get("expected_action") or item.get("expected_actions") or "").strip(),
    }


def _build_risk_analysis_prompt(structured_requirements: list[dict[str, Any]], regeneration_context: dict[str, Any] | None = None) -> str:
    payload = json.dumps({"structured_requirements": structured_requirements}, ensure_ascii=False, separators=(",", ":"))
    schema_blob = json.dumps(
        {
            "risk_analysis": [
                {
                    "risk_id": "QA-R-001",
                    "requirement": "QA-FR-01",
                    "area": "Authentication",
                    "risk_statement": "Unauthenticated users may access Q&A pages.",
                    "likelihood": 3,
                    "impact": 5,
                    "score": 15,
                    "priority": "High",
                    "design_response": "Use login-required redirect and rejected-request checks.",
                }
            ]
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )
    prompt = (
        "Apply the risk-prioritization skill to the structured requirements. "
        "Return only the document-aligned requirement risk analysis table. "
        f"Output schema: {schema_blob}. "
        f"Input: {payload}"
    )
    return append_regeneration_instructions(prompt, regeneration_context)


def _normalize_risk_row(item: dict[str, Any], index: int) -> dict[str, Any]:
    requirement_id = str(item.get("requirement") or item.get("requirement_id") or item.get("req") or f"REQ-{index:03d}").strip()
    likelihood = _bounded_int(item.get("likelihood") or item.get("l"), 3, 1, 5)
    impact = _bounded_int(item.get("impact") or item.get("i"), 3, 1, 5)
    score = _bounded_int(item.get("score"), likelihood * impact, 1, 25)
    priority = _normalize_priority(item.get("priority") or item.get("test_priority"), score)
    area = str(item.get("area") or item.get("risk_category") or "Functional").strip()
    statement = str(
        item.get("risk_statement")
        or item.get("requirement_derived_risk_statement")
        or item.get("rationale")
        or "The requirement may fail and produce incorrect observable behavior."
    ).strip()
    risk_id = str(item.get("risk_id") or default_risk_id(requirement_id, index)).strip()
    return {
        "risk_id": risk_id,
        "requirement": requirement_id,
        "area": area,
        "risk_statement": statement,
        "likelihood": likelihood,
        "impact": impact,
        "score": score,
        "priority": priority,
        "design_response": str(item.get("design_response") or item.get("test_mitigation_strategy") or "").strip(),
        # Legacy aliases retained for existing pages/export helpers.
        "requirement_id": requirement_id,
        "risk_score": score,
        "test_priority": priority,
        "risk_category": area,
        "rationale": statement,
        "residual_risk": str(item.get("residual_risk") or "").strip(),
    }


def _stringify(value: Any) -> str:
    if isinstance(value, list):
        return " | ".join(str(item).strip() for item in value if str(item).strip())
    return str(value or "").strip()


def _bounded_int(value: Any, default: int, minimum: int, maximum: int) -> int:
    try:
        number = int(round(float(value)))
    except (TypeError, ValueError):
        number = default
    return max(minimum, min(maximum, number))


def _normalize_priority(value: Any, score: int) -> str:
    text = str(value or "").strip().lower()
    if text in {"high", "h", "高"}:
        return "High"
    if text in {"low", "l", "低"}:
        return "Low"
    if text in {"medium", "m", "中"}:
        return "Medium"
    if score >= 15:
        return "High"
    if score >= 8:
        return "Medium"
    return "Low"


def analyze_risks_locally(structured_requirements: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return score_requirement_rows(structured_requirements)
