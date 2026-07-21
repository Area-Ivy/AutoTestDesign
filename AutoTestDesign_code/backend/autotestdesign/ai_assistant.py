from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path
from typing import Any

from .models import CoverageItem, RequirementInput, RiskScore, Strategy, StructuredRequirement, TestCase
from .remote_claude import RemoteClaudeConfig, deploy_local_project, ensure_remote_skills, extract_json_payload, run_remote_prompt


REQUIREMENT_SKILLS = ["requirement-analysis", "risk-prioritization", "black-box-test-design"]
ORACLE_SKILLS = ["oracle-generation"]
OPTIMIZATION_SKILLS = ["suite-optimization"]


def analyze_project_with_ai(
    requirements: list[RequirementInput],
    config: RemoteClaudeConfig,
    target_code_path: str | Path,
) -> dict[str, Any]:
    deployment = deploy_local_project(config, target_code_path)
    runtime_config = replace(config, remote_workdir=deployment["remote_project_dir"])
    deployed_skills = ensure_remote_skills(config, REQUIREMENT_SKILLS)
    requirement_results: list[dict[str, Any]] = []
    risk_results: list[dict[str, Any]] = []
    strategy_results: list[dict[str, Any]] = []
    review_suggestions: list[str] = []
    uncertainties: list[str] = []
    raw_requirement_responses: dict[str, str] = {}

    for requirement in requirements:
        requirement_prompt = _build_requirement_prompt(requirement)
        requirement_response = run_remote_prompt(requirement_prompt, runtime_config, REQUIREMENT_SKILLS)
        raw_requirement_responses[requirement.requirement_id] = requirement_response
        requirement_payload = extract_json_payload(requirement_response)
        analysis = requirement_payload.get("requirement_analysis", requirement_payload)
        if isinstance(analysis, dict):
            requirement_results.append(
                {
                    "requirement_id": requirement.requirement_id,
                    "input_fields": analysis.get("input_fields", []),
                    "data_ranges": analysis.get("data_ranges", []),
                    "conditions": analysis.get("conditions", []),
                    "expected_actions": analysis.get("expected_actions", []),
                    "coverage_items": analysis.get("coverage_items", []),
                    "recommended_techniques": analysis.get("recommended_techniques", []),
                }
            )
            risk_results.append(
                {
                    "requirement_id": requirement.requirement_id,
                    **(analysis.get("risk_assessment", {}) if isinstance(analysis.get("risk_assessment"), dict) else {}),
                }
            )
            strategy_results.append(
                {
                    "requirement_id": requirement.requirement_id,
                    **(analysis.get("strategy", {}) if isinstance(analysis.get("strategy"), dict) else {}),
                }
            )
            review_suggestions = _merge_string_lists(review_suggestions, analysis.get("review_suggestions", []))
            uncertainties = _merge_string_lists(uncertainties, analysis.get("uncertainties", []))

    payload = {
        "requirements": requirement_results,
        "risk_scores": risk_results,
        "strategies": strategy_results,
        "review_suggestions": review_suggestions,
        "uncertainties": uncertainties,
    }
    payload["_raw_response"] = {
        "requirements": raw_requirement_responses,
    }
    payload["_code_context_path"] = str(target_code_path)
    payload["project_deployment"] = deployment
    payload["deployed_skills"] = deployed_skills
    return payload


def merge_structured_with_ai(
    structured_requirements: list[StructuredRequirement],
    ai_payload: dict[str, Any],
) -> list[StructuredRequirement]:
    if not ai_payload:
        return structured_requirements

    ai_requirements = {
        str(item.get("requirement_id", "")).strip(): item
        for item in ai_payload.get("requirements", [])
        if str(item.get("requirement_id", "")).strip()
    }
    merged: list[StructuredRequirement] = []
    for structured in structured_requirements:
        ai_item = ai_requirements.get(structured.requirement.requirement_id)
        if not ai_item:
            merged.append(structured)
            continue
        merged.append(
            replace(
                structured,
                coverage_items=_merge_coverage_items(
                    structured.requirement.requirement_id,
                    structured.coverage_items,
                    ai_item.get("coverage_items", []),
                ),
            )
        )
    return merged


def synthesize_expected_result_with_ai(
    requirement: StructuredRequirement,
    test_data: dict[str, Any],
    config: RemoteClaudeConfig,
    target_code_path: str | Path,
    fallback_result: str,
) -> str:
    if not config.is_configured():
        return fallback_result

    deployment = deploy_local_project(config, target_code_path)
    runtime_config = replace(config, remote_workdir=deployment["remote_project_dir"])
    prompt = _build_oracle_prompt(requirement, test_data, deployment["remote_project_dir"], fallback_result)
    ensure_remote_skills(config, ORACLE_SKILLS)
    response = run_remote_prompt(prompt, runtime_config, ORACLE_SKILLS)
    payload = extract_json_payload(response)
    expected = str(payload.get("expected_result", "")).strip()
    return expected or fallback_result


def merge_risk_scores_with_ai(risk_scores: list[RiskScore], ai_payload: dict[str, Any]) -> list[RiskScore]:
    ai_by_id = {
        str(item.get("requirement_id", "")).strip(): item
        for item in ai_payload.get("risk_scores", [])
        if isinstance(item, dict) and str(item.get("requirement_id", "")).strip()
    }
    merged: list[RiskScore] = []
    for risk in risk_scores:
        ai_item = ai_by_id.get(risk.requirement_id)
        if not ai_item:
            merged.append(risk)
            continue
        merged.append(
            RiskScore(
                requirement_id=risk.requirement_id,
                likelihood=_clamp_score(ai_item.get("likelihood"), risk.likelihood),
                impact=_clamp_score(ai_item.get("impact"), risk.impact),
                security_impact=_clamp_score(ai_item.get("security_impact"), risk.security_impact),
                complexity=_clamp_score(ai_item.get("complexity"), risk.complexity),
                usage_frequency=_clamp_score(ai_item.get("usage_frequency"), risk.usage_frequency),
                total_score=round(
                    float(ai_item.get("total_score", risk.total_score))
                    if _is_number(ai_item.get("total_score"))
                    else risk.total_score,
                    2,
                ),
                priority=_normalize_priority(ai_item.get("priority"), risk.priority),
                rationale=str(ai_item.get("rationale") or risk.rationale).strip(),
                risk_category=str(ai_item.get("risk_category") or risk.risk_category).strip() or "Functional",
                residual_risk=str(ai_item.get("residual_risk") or risk.residual_risk).strip(),
                risk_id=str(ai_item.get("risk_id") or risk.risk_id).strip(),
            )
        )
    return merged


def merge_strategies_with_ai(strategies: list[Strategy], ai_payload: dict[str, Any]) -> list[Strategy]:
    ai_by_id = {
        str(item.get("requirement_id", "")).strip(): item
        for item in ai_payload.get("strategies", [])
        if isinstance(item, dict) and str(item.get("requirement_id", "")).strip()
    }
    merged: list[Strategy] = []
    for strategy in strategies:
        ai_item = ai_by_id.get(strategy.requirement_id)
        if not ai_item:
            merged.append(strategy)
            continue
        merged.append(
            Strategy(
                requirement_id=strategy.requirement_id,
                techniques=_merge_string_lists(strategy.techniques, ai_item.get("techniques", [])),
                rationale=str(ai_item.get("rationale") or strategy.rationale).strip(),
            )
        )
    return merged


def enrich_test_oracles_with_ai(
    test_cases: list[TestCase],
    structured_requirements: list[StructuredRequirement],
    config: RemoteClaudeConfig,
    target_code_path: str | Path,
) -> tuple[list[TestCase], dict[str, Any]]:
    deployment = deploy_local_project(config, target_code_path)
    runtime_config = replace(config, remote_workdir=deployment["remote_project_dir"])
    deployed_skills = ensure_remote_skills(config, ORACLE_SKILLS)
    requirement_map = {item.requirement.requirement_id: item for item in structured_requirements}
    grouped: dict[str, list[TestCase]] = {}
    for case in test_cases:
        grouped.setdefault(case.requirement_id, []).append(case)

    oracle_results: dict[str, str] = {}
    rationales: dict[str, str] = {}
    raw_responses: dict[str, list[str]] = {}
    errors: list[str] = []

    for requirement_id, cases in grouped.items():
        requirement = requirement_map.get(requirement_id)
        if not requirement:
            continue
        for batch_index, case_batch in enumerate(_chunk_list(cases, 8), start=1):
            prompt = _build_batch_oracle_prompt(requirement, case_batch, deployment["remote_project_dir"])
            try:
                response = run_remote_prompt(prompt, runtime_config, ORACLE_SKILLS)
                raw_responses.setdefault(requirement_id, []).append(response)
                payload = extract_json_payload(response)
            except Exception as error:  # noqa: BLE001
                errors.append(f"{requirement_id} batch {batch_index}: {error}")
                continue
            for item in payload.get("oracle_results", []):
                if not isinstance(item, dict):
                    continue
                test_id = str(item.get("test_id", "")).strip()
                expected = str(item.get("expected_result", "")).strip()
                rationale = str(item.get("rationale", "")).strip()
                if test_id and expected:
                    oracle_results[test_id] = expected
                    if rationale:
                        rationales[test_id] = rationale

    enriched = [
        replace(case, expected_result=oracle_results.get(case.test_id, case.expected_result))
        for case in test_cases
    ]
    return enriched, {
        "status": "applied" if oracle_results else "fallback",
        "oracle_count": len(oracle_results),
        "rationales": rationales,
        "errors": errors,
        "project_deployment": deployment,
        "deployed_skills": deployed_skills,
        "_raw_response": raw_responses,
    }


def optimize_suite_with_ai(
    test_cases: list[TestCase],
    config: RemoteClaudeConfig,
    max_cases: int | None = None,
) -> tuple[list[str], dict[str, Any]]:
    if not test_cases:
        return [], {"status": "fallback", "selected_test_ids": []}
    deployed_skills = ensure_remote_skills(config, OPTIMIZATION_SKILLS)
    effective_max = max_cases or min(12, max(1, len(test_cases) // 2))
    prompt = _build_suite_optimization_prompt(test_cases, effective_max)
    response = run_remote_prompt(prompt, config, OPTIMIZATION_SKILLS)
    payload = extract_json_payload(response)
    selected = [
        str(item).strip()
        for item in payload.get("selected_test_ids", [])
        if str(item).strip()
    ]
    return selected, {
        "status": "applied" if selected else "fallback",
        "selected_test_ids": selected,
        "rationale": str(payload.get("rationale", "")).strip(),
        "review_suggestions": _normalize_string_list(payload.get("review_suggestions", [])),
        "deployed_skills": deployed_skills,
        "_raw_response": response,
    }


def _build_requirement_prompt(requirement: RequirementInput) -> str:
    payload = json.dumps(requirement.to_dict(), ensure_ascii=False, separators=(",", ":"))
    schema_blob = json.dumps(
        {
            "requirement_analysis": {
                "requirement_id": "LR-001",
                "input_fields": [{"name": "username", "data_range": "..."}],
                "data_ranges": [{"field": "username", "range": "..."}],
                "conditions": ["..."],
                "expected_actions": ["..."],
                "states": ["..."],
                "transitions": [{"from": "...", "event": "...", "to": "..."}],
                "coverage_items": [{"item_type": "Condition", "name": "...", "description": "...", "data_range": "", "rationale": "..."}],
                "recommended_techniques": ["..."],
                "risk_assessment": {"likelihood": 75, "impact": 85, "security_impact": 90, "complexity": 65, "usage_frequency": 80, "total_score": 79.5, "priority": "High", "rationale": "..."},
                "strategy": {"techniques": ["Equivalence Partitioning"], "rationale": "..."},
                "review_suggestions": ["..."],
                "uncertainties": ["..."],
            }
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )
    return (
        "Apply the requirement-analysis skill to this requirement. "
        f"Output schema: {schema_blob}. "
        f"Requirement: {payload}"
    )


def _build_oracle_prompt(
    requirement: StructuredRequirement,
    test_data: dict[str, Any],
    remote_project_dir: str,
    fallback_result: str,
) -> str:
    payload = json.dumps(
        {"requirement": requirement.to_dict(), "test_data": test_data, "fallback_expected_result": fallback_result},
        ensure_ascii=False,
        separators=(",", ":"),
    )
    return (
        "Apply the oracle-generation skill to synthesize a test oracle. "
        f"Workspace: {json.dumps(remote_project_dir, ensure_ascii=False)}. "
        'Output schema: {"expected_result": "...", "rationale": "..."}. '
        f"Input: {payload}"
    )


def _build_batch_oracle_prompt(
    requirement: StructuredRequirement,
    test_cases: list[TestCase],
    remote_project_dir: str,
) -> str:
    cases_blob = json.dumps(
        [
            {
                "test_id": case.test_id,
                "title": case.title,
                "technique": case.technique,
                "priority": case.priority,
                "test_data": case.test_data,
                "fallback_expected_result": case.expected_result,
            }
            for case in test_cases
        ],
        ensure_ascii=False,
        separators=(",", ":"),
    )
    requirement_blob = json.dumps(requirement.to_dict(), ensure_ascii=False, separators=(",", ":"))
    schema_blob = json.dumps(
        {
            "oracle_results": [
                {
                    "test_id": "TC-001",
                    "expected_result": "...",
                    "rationale": "...",
                }
            ]
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )
    return (
        "Apply the oracle-generation skill to synthesize expected results for these test cases. "
        f"Workspace: {json.dumps(remote_project_dir, ensure_ascii=False)}. "
        f"Output schema: {schema_blob}. "
        f"Input — Requirement: {requirement_blob}. Test cases: {cases_blob}"
    )


def _build_suite_optimization_prompt(test_cases: list[TestCase], max_cases: int) -> str:
    cases_blob = json.dumps(
        [
            {
                "test_id": case.test_id,
                "requirement_id": case.requirement_id,
                "title": case.title,
                "technique": case.technique,
                "priority": case.priority,
                "coverage_count": len(case.coverage_item_ids),
            }
            for case in test_cases
        ],
        ensure_ascii=False,
        separators=(",", ":"),
    )
    schema_blob = json.dumps(
        {
            "selected_test_ids": ["TC-001", "TC-002"],
            "rationale": "...",
            "review_suggestions": ["..."],
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )
    return (
        "Apply the suite-optimization skill. "
        f"Max cases: {max_cases}. "
        f"Output schema: {schema_blob}. "
        f"Test cases: {cases_blob}"
    )


def _merge_string_lists(base: list[str], extra: list[Any]) -> list[str]:
    seen: set[str] = set()
    values: list[str] = []
    for item in [*base, *_normalize_string_list(extra)]:
        key = item.strip().lower()
        if item.strip() and key not in seen:
            seen.add(key)
            values.append(item.strip())
    return values


def _merge_coverage_items(
    requirement_id: str,
    base: list[CoverageItem],
    extra: list[Any],
) -> list[CoverageItem]:
    merged: dict[str, CoverageItem] = {item.item_id: item for item in base}
    next_index = 1
    for raw in extra:
        if not isinstance(raw, dict):
            continue
        item_type = str(raw.get("item_type", "")).strip() or "Coverage"
        name = str(raw.get("name", "")).strip() or f"AI item {next_index}"
        description = str(raw.get("description", "")).strip() or name
        data_range = str(raw.get("data_range", "")).strip()
        rationale = str(raw.get("rationale", "")).strip() or "AI-assisted coverage suggestion."
        item_id = f"{requirement_id}-CI-AI-{next_index:02d}"
        while item_id in merged:
            next_index += 1
            item_id = f"{requirement_id}-CI-AI-{next_index:02d}"
        merged[item_id] = CoverageItem(
            item_id=item_id,
            requirement_id=requirement_id,
            item_type=item_type,
            name=name,
            description=description,
            risk_score=_clamp_score(raw.get("risk_score"), 50),
            data_range=data_range,
            source="ai_remote_claude_code",
            rationale=rationale,
        )
        next_index += 1
    return list(merged.values())


def _normalize_string_list(values: list[Any]) -> list[str]:
    result: list[str] = []
    for value in values:
        text = str(value).strip()
        if text:
            result.append(text)
    return result


def _chunk_list(values: list[Any], chunk_size: int) -> list[list[Any]]:
    return [values[index : index + chunk_size] for index in range(0, len(values), chunk_size)]


def _clamp_score(value: Any, fallback: int) -> int:
    if _is_number(value):
        return max(0, min(100, int(round(float(value)))))
    return fallback


def _normalize_priority(value: Any, fallback: str) -> str:
    text = str(value or "").strip().title()
    return text if text in {"High", "Medium", "Low"} else fallback


def _is_number(value: Any) -> bool:
    try:
        float(value)
    except (TypeError, ValueError):
        return False
    return True
