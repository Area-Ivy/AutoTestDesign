from __future__ import annotations

import time
from dataclasses import replace
from pathlib import Path
from typing import Any, Iterable

from .ai_assistant import (
    analyze_project_with_ai,
    enrich_test_oracles_with_ai,
    merge_structured_with_ai,
    merge_risk_scores_with_ai,
    merge_strategies_with_ai,
    optimize_suite_with_ai,
)
from .generators import generate_all_tests, select_strategies
from .models import CoverageItem, ProjectArtifacts, RequirementInput, ReviewLogEntry, RiskScore, Strategy, StructuredRequirement, TestCase
from .optimizer import optimize_suite
from .parser import load_requirements_from_csv, parse_plain_text, parse_requirements
from .remote_claude import RemoteClaudeConfig
from .risk import score_requirements
from .skill_registry import load_project_skills
from .workflow_service import (
    analyze_test_results,
    generate_black_box_cases_from_requirements,
    generate_detailed_test_cases,
    identify_coverage_items_from_black_box_cases,
)


def build_artifacts(
    requirements: list[RequirementInput],
    review_log: list[ReviewLogEntry] | None = None,
    max_optimized_cases: int | None = None,
    coverage_overrides: dict[str, list[CoverageItem]] | None = None,
    strategy_overrides: dict[str, Strategy] | None = None,
    test_case_overrides: dict[str, TestCase] | None = None,
    remote_claude_config: RemoteClaudeConfig | None = None,
    target_code_path: str | Path | None = None,
    project_concept: dict[str, Any] | None = None,
) -> ProjectArtifacts:
    start = time.perf_counter()
    stage_summary: list[dict[str, Any]] = []

    stage_start = time.perf_counter()
    structured = parse_requirements(requirements)
    structured = _apply_coverage_overrides(structured, coverage_overrides or {})
    _record_stage(
        stage_summary,
        "Requirement Structuring",
        stage_start,
        {"requirements": len(requirements)},
        {
            "structured_requirements": len(structured),
            "coverage_items": sum(len(item.coverage_items) for item in structured),
        },
        "Raw requirements are parsed into structured fields, conditions, expected actions, and initial coverage items.",
    )
    ai_analysis: dict[str, object] = {}

    stage_start = time.perf_counter()
    risks = score_requirements(requirements)
    _record_stage(
        stage_summary,
        "Risk Analysis",
        stage_start,
        {"requirements": len(requirements)},
        {"risk_scores": len(risks), "high_priority": sum(1 for risk in risks if risk.priority == "High")},
        "Each requirement receives a risk ID, weighted score, priority, category, rationale, and residual risk.",
    )

    strategies = select_strategies(structured)
    strategies = _apply_strategy_overrides(strategies, strategy_overrides or {})

    stage_start = time.perf_counter()
    structured_rows = [_structured_requirement_to_workflow_row(item) for item in structured]
    risk_rows = [item.to_dict() for item in risks]
    black_box_rows = generate_black_box_cases_from_requirements(
        structured_requirements=structured_rows,
        risk_analysis=risk_rows,
    )
    _record_stage(
        stage_summary,
        "Black-Box Test Case Generation",
        stage_start,
        {"structured_requirements": len(structured), "risk_scores": len(risks)},
        {
            "black_box_test_cases": len(black_box_rows),
            "techniques": sorted({str(case.get("technique", "")) for case in black_box_rows if case.get("technique")}),
        },
        "Initial black-box cases are generated directly from structured requirements and risk analysis using ISO 29119-4 EP/BV/DT techniques.",
    )

    stage_start = time.perf_counter()
    coverage_payload = identify_coverage_items_from_black_box_cases(
        black_box_test_cases=black_box_rows,
        structured_requirements=structured_rows,
        risk_analysis=risk_rows,
    )
    coverage_rows = coverage_payload["coverage_items"]
    coverage_mappings = coverage_payload["coverage_mappings"]
    black_box_rows = coverage_payload["black_box_test_cases"]
    coverage_items = _coverage_rows_to_items(coverage_rows)
    black_box_tests = _black_box_rows_to_test_cases(black_box_rows)
    black_box_tests = _apply_test_case_overrides(black_box_tests, test_case_overrides or {})
    _record_stage(
        stage_summary,
        "Coverage Item Identification",
        stage_start,
        {"black_box_test_cases": len(black_box_rows)},
        {"coverage_items": len(coverage_items), "coverage_mappings": len(coverage_mappings)},
        "Coverage items are identified after black-box generation, with CI-compatible IDs and EP/BV/DT coverage labels mapped back to test cases.",
    )

    stage_start = time.perf_counter()
    detailed_test_cases = generate_detailed_test_cases(
        black_box_test_cases=[case.to_dict() for case in black_box_tests],
        coverage_items=coverage_rows,
        mode="solution1",
    )
    _record_stage(
        stage_summary,
        "Detailed Test Case Generation",
        stage_start,
        {"black_box_test_cases": len(black_box_tests), "coverage_items": len(coverage_items)},
        {"detailed_test_cases": len(detailed_test_cases)},
        "Detailed tests are generated with Solution 1: one isolated detailed test per atomic coverage item.",
    )

    stage_start = time.perf_counter()
    result_analysis = analyze_test_results(
        coverage_items=coverage_rows,
        detailed_test_cases=detailed_test_cases,
        black_box_test_cases=[case.to_dict() for case in black_box_tests],
        coverage_mappings=coverage_mappings,
    )
    traceability_rows = list(result_analysis.get("traceability_rows", []))
    _record_stage(
        stage_summary,
        "Result Analysis",
        stage_start,
        {"coverage_items": len(coverage_items), "detailed_test_cases": len(detailed_test_cases)},
        {
            "coverage_rate": result_analysis.get("coverage_summary", {}).get("coverage_rate", 0),
            "coverage_gaps": len(result_analysis.get("coverage_gaps", [])),
        },
        "Coverage rate, technique statistics, gaps, mapping matrix, and result summary are derived from coverage mappings and detailed tests.",
    )
    elapsed = time.perf_counter() - start
    skills = [skill.to_dict() for skill in load_project_skills()]
    prompt_design = _build_prompt_design(ai_analysis)
    coverage_risk_scores = _score_coverage_items(coverage_items, risks)
    coverage_strategies = _select_coverage_strategies(coverage_items, coverage_risk_scores)
    test_oracles: list[dict[str, Any]] = []
    optimized = black_box_tests
    execution_results = _build_execution_results(black_box_tests, optimized, test_oracles)
    result_analysis["traceability_matrix"] = traceability_rows
    result_analysis["coverage_strategy_count"] = len(coverage_strategies)
    result_analysis["state_model_count"] = 0
    improvement_evidence = _build_improvement_evidence(
        structured,
        strategies,
        black_box_tests,
        coverage_overrides or {},
        strategy_overrides or {},
        test_case_overrides or {},
        review_log or [],
    )
    return ProjectArtifacts(
        requirements=requirements,
        structured_requirements=structured,
        coverage_items=coverage_items,
        risk_scores=risks,
        strategies=strategies,
        test_cases=black_box_tests,
        optimized_test_cases=optimized,
        review_log=review_log or [],
        generation_time_seconds=round(elapsed, 4),
        coverage_risk_scores=coverage_risk_scores,
        coverage_strategies=coverage_strategies,
        black_box_test_cases=black_box_tests,
        coverage_mappings=coverage_mappings,
        detailed_test_cases=detailed_test_cases,
        state_models=[],
        test_oracles=test_oracles,
        traceability_rows=traceability_rows,
        execution_results=execution_results,
        stage_summary=stage_summary,
        skills=skills,
        ai_analysis=ai_analysis,
        project_concept=project_concept or {},
        prompt_design=prompt_design,
        result_analysis=result_analysis,
        improvement_evidence=improvement_evidence,
    )


def build_from_csv(path: str | Path) -> ProjectArtifacts:
    return build_artifacts(load_requirements_from_csv(path))


def build_from_text(text: str) -> ProjectArtifacts:
    return build_artifacts(parse_plain_text(text))


def _structured_requirement_to_workflow_row(structured: StructuredRequirement) -> dict[str, Any]:
    requirement = structured.requirement
    input_fields = [
        item.name or item.description
        for item in structured.coverage_items
        if item.item_type in {"Input Field", "Equivalence Partition"}
    ]
    data_ranges = [
        item.data_range or item.description
        for item in structured.coverage_items
        if item.data_range or item.item_type == "Boundary"
    ]
    conditions = [
        item.description
        for item in structured.coverage_items
        if item.item_type == "Condition"
    ]
    expected_actions = [
        item.description
        for item in structured.coverage_items
        if item.item_type == "Expected Action"
    ]
    return {
        "id": requirement.requirement_id,
        "requirement_id": requirement.requirement_id,
        "requirement": requirement.raw_text,
        "requirement_description": requirement.raw_text,
        "module": requirement.module,
        "title": requirement.title,
        "input_fields": " | ".join(dict.fromkeys(value for value in input_fields if value)) or "primary user input or context",
        "data_ranges": " | ".join(dict.fromkeys(value for value in data_ranges if value)) or "valid | invalid | boundary",
        "conditions": " | ".join(dict.fromkeys(value for value in conditions if value)) or "normal and rejected behavior",
        "expected_actions": " | ".join(dict.fromkeys(value for value in expected_actions if value)) or "system produces the stated observable behavior",
    }


def _coverage_rows_to_items(rows: list[dict[str, Any]]) -> list[CoverageItem]:
    items: list[CoverageItem] = []
    for index, row in enumerate(rows, start=1):
        coverage_id = str(row.get("coverage_id") or row.get("id") or row.get("coverage_item_id") or f"CI-{index:03d}").strip()
        items.append(
            CoverageItem(
                item_id=coverage_id,
                requirement_id=str(row.get("requirement") or row.get("requirement_id") or "").strip(),
                item_type=str(row.get("coverage_dimension") or row.get("item_type") or "Black-Box Coverage").strip(),
                name=str(row.get("coverage_label") or row.get("coverage_item") or row.get("test_point") or coverage_id).strip(),
                description=str(row.get("coverage_item") or row.get("test_point") or row.get("description") or "").strip(),
                risk_id=str(row.get("risk") or row.get("risk_id") or "").strip(),
                risk_score=_bounded_score(row.get("risk_score", 50)),
                data_range=str(row.get("data_range") or "").strip(),
                source=str(row.get("source") or "black-box-derived").strip(),
                rationale=str(row.get("rationale") or "Identified from initial black-box test case generation.").strip(),
                coverage_criterion=str(row.get("coverage_criterion") or row.get("method") or row.get("suggested_test_method") or "").strip(),
                target_coverage_level=str(row.get("target_coverage_level") or "").strip(),
                parent_item_id=str(row.get("parent_item_id") or "").strip(),
                coverage_label=str(row.get("coverage_label") or "").strip(),
                source_test_case_ids=_text_list(row.get("source_test_case_ids") or row.get("linked_test_cases")),
                coverage_status=str(row.get("coverage_status") or "Uncovered").strip(),
            )
        )
    return items


def _black_box_rows_to_test_cases(rows: list[dict[str, Any]]) -> list[TestCase]:
    cases: list[TestCase] = []
    for index, row in enumerate(rows, start=1):
        test_id = str(row.get("case_id") or row.get("id") or row.get("test_id") or row.get("test_case_id") or f"TC-{index:03d}").strip()
        requirement_id = str(row.get("req") or row.get("requirement_id") or "").strip()
        technique = str(row.get("technique") or row.get("test_method") or "Equivalence Partitioning").strip()
        cases.append(
            TestCase(
                test_id=test_id,
                requirement_id=requirement_id,
                title=str(row.get("case_name") or row.get("title") or test_id).strip(),
                technique=technique,
                priority=str(row.get("priority") or row.get("test_priority") or "Medium").strip(),
                coverage_item_ids=[],
                preconditions=_text_list(row.get("preconditions")),
                steps=_text_list(row.get("test_steps") or row.get("steps")),
                test_data=_dict_test_data(row.get("test_data") or row.get("input")),
                expected_result=str(row.get("expected_result") or row.get("expected") or "").strip(),
                traceability=f"{requirement_id} -> {technique}",
                risk_id=str(row.get("risk") or row.get("risk_id") or "").strip(),
                risk_score=_bounded_score(row.get("risk_score", 50)),
                automated=False,
                skill_ids=["black-box-test-design"],
                post_conditions=_text_list(row.get("post_conditions")),
                test_level=str(row.get("test_level") or "System").strip(),
                test_type=str(row.get("test_type") or "Functional").strip(),
                execution_status=str(row.get("execution_status") or "Not Run").strip(),
            )
        )
    return cases


def _text_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    if isinstance(value, (tuple, set)):
        return [str(item).strip() for item in value if str(item).strip()]
    return [part.strip() for part in str(value).replace(";", "|").split("|") if part.strip()]


def _dict_test_data(value: Any) -> dict[str, Any]:
    if isinstance(value, dict):
        return value
    return {"values": _text_list(value)}


def _apply_coverage_overrides(
    structured_requirements: list[StructuredRequirement],
    coverage_overrides: dict[str, list[CoverageItem]],
) -> list[StructuredRequirement]:
    if not coverage_overrides:
        return structured_requirements

    overridden: list[StructuredRequirement] = []
    for structured in structured_requirements:
        items = coverage_overrides.get(structured.requirement.requirement_id)
        overridden.append(
            StructuredRequirement(
                requirement=structured.requirement,
                coverage_items=items if items is not None else structured.coverage_items,
            )
        )
    return overridden


def _attach_risk_ids_to_coverage_items(
    structured_requirements: list[StructuredRequirement],
    risk_scores: list[RiskScore],
) -> None:
    risk_id_by_requirement = {risk.requirement_id: risk.risk_id for risk in risk_scores}
    for structured in structured_requirements:
        risk_id = risk_id_by_requirement.get(structured.requirement.requirement_id, "")
        for item in structured.coverage_items:
            item.risk_id = item.risk_id or risk_id


def _attach_risk_ids_to_test_cases(test_cases: list[TestCase], risk_scores: list[RiskScore]) -> None:
    risk_id_by_requirement = {risk.requirement_id: risk.risk_id for risk in risk_scores}
    for case in test_cases:
        case.risk_id = case.risk_id or risk_id_by_requirement.get(case.requirement_id, "")


def _apply_strategy_overrides(
    strategies: list[Strategy],
    strategy_overrides: dict[str, Strategy],
) -> list[Strategy]:
    if not strategy_overrides:
        return strategies
    overridden: list[Strategy] = []
    for strategy in strategies:
        overridden.append(strategy_overrides.get(strategy.requirement_id, strategy))
    return overridden


def _apply_test_case_overrides(
    test_cases: list[TestCase],
    test_case_overrides: dict[str, TestCase],
) -> list[TestCase]:
    if not test_case_overrides:
        return test_cases
    return [test_case_overrides.get(case.test_id, case) for case in test_cases]


def _record_stage(
    stage_summary: list[dict[str, Any]],
    name: str,
    started_at: float,
    input_counts: dict[str, Any],
    output_counts: dict[str, Any],
    review_note: str,
) -> None:
    stage_summary.append(
        {
            "stage_order": len(stage_summary) + 1,
            "stage": name,
            "duration_seconds": round(time.perf_counter() - started_at, 4),
            "input_counts": input_counts,
            "output_counts": output_counts,
            "designer_review_record": review_note,
        }
    )


def _score_coverage_items(
    coverage_items: list[CoverageItem],
    risk_scores: list[RiskScore],
) -> list[dict[str, Any]]:
    risk_by_requirement = {risk.requirement_id: risk for risk in risk_scores}
    rows: list[dict[str, Any]] = []
    for item in coverage_items:
        requirement_risk = risk_by_requirement.get(item.requirement_id)
        score = _bounded_score(item.risk_score if item.risk_score is not None else (requirement_risk.total_score if requirement_risk else 50))
        item.risk_score = score
        likelihood = _scale_1_to_5(requirement_risk.likelihood if requirement_risk else score)
        impact = max(_scale_1_to_5(requirement_risk.impact if requirement_risk else score), _impact_boost_for_coverage(item))
        priority = _priority_from_score(score)
        rows.append(
            {
                "coverage_item_id": item.item_id,
                "requirement_id": item.requirement_id,
                "risk_id": item.risk_id or (requirement_risk.risk_id if requirement_risk else ""),
                "likelihood": likelihood,
                "impact": impact,
                "score": score,
                "matrix_score": likelihood * impact,
                "priority": priority,
                "rationale": _coverage_risk_rationale(item, requirement_risk, priority),
            }
        )
    return rows


def _select_coverage_strategies(
    coverage_items: list[CoverageItem],
    coverage_risk_scores: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    risk_by_coverage_id = {row["coverage_item_id"]: row for row in coverage_risk_scores}
    rows: list[dict[str, Any]] = []
    for item in coverage_items:
        risk_row = risk_by_coverage_id.get(item.item_id, {})
        selected_methods = _black_box_methods_for_coverage(item)
        coverage_criterion = item.coverage_criterion or selected_methods[0]
        target_level = item.target_coverage_level or _default_target_level(selected_methods)
        rows.append(
            {
                "strategy_id": f"STR-{item.item_id}",
                "coverage_item_id": item.item_id,
                "requirement_id": item.requirement_id,
                "risk_id": item.risk_id,
                "risk_score": risk_row.get("score", item.risk_score),
                "test_priority": risk_row.get("priority", _priority_from_score(item.risk_score)),
                "coverage_dimension": item.item_type,
                "selected_methods": selected_methods,
                "suggested_test_method": selected_methods[0],
                "coverage_criterion": coverage_criterion,
                "target_coverage_level": target_level,
                "white_box_criterion": _white_box_criterion_for_coverage(item),
                "selection_rationale": _strategy_rationale(item, selected_methods, target_level),
            }
        )
    return rows


def _derive_requirement_strategies_from_coverage(
    structured_requirements: list[StructuredRequirement],
    coverage_strategies: list[dict[str, Any]],
    fallback_strategies: list[Strategy],
) -> list[Strategy]:
    strategies_by_requirement = {strategy.requirement_id: strategy for strategy in fallback_strategies}
    coverage_by_requirement: dict[str, list[dict[str, Any]]] = {}
    for row in coverage_strategies:
        coverage_by_requirement.setdefault(str(row.get("requirement_id", "")), []).append(row)

    strategies: list[Strategy] = []
    for structured in structured_requirements:
        requirement_id = structured.requirement.requirement_id
        methods: list[str] = []
        for row in coverage_by_requirement.get(requirement_id, []):
            for method in row.get("selected_methods", []):
                if method not in methods:
                    methods.append(method)
        fallback = strategies_by_requirement.get(requirement_id)
        if not methods and fallback:
            methods = list(fallback.techniques)
        if not methods:
            methods = ["Equivalence Partitioning", "Decision Table Testing"]
        strategies.append(
            Strategy(
                requirement_id=requirement_id,
                techniques=methods,
                rationale="Requirement-level strategy is summarized from coverage-item strategies for generation compatibility.",
                entry_criteria=[
                    "Requirements are structured and reviewed",
                    "Coverage item risks have been scored",
                    "Selected methods are confirmed or edited by the designer",
                ],
                exit_criteria=[
                    "Each high-risk coverage item maps to at least one test case",
                    "Generated cases retain requirement_id, risk_id, and coverage_item_id traceability",
                ],
                test_environment_needs=[
                    "Target application test database or isolated fixture data",
                    "Django test client or equivalent request-level harness",
                ],
            )
        )
    return strategies


def _align_coverage_strategies_with_requirement_strategy(
    coverage_strategies: list[dict[str, Any]],
    strategies: list[Strategy],
) -> list[dict[str, Any]]:
    methods_by_requirement = {strategy.requirement_id: strategy.techniques for strategy in strategies}
    aligned: list[dict[str, Any]] = []
    for row in coverage_strategies:
        allowed = methods_by_requirement.get(str(row.get("requirement_id", "")), [])
        selected = [method for method in row.get("selected_methods", []) if not allowed or method in allowed]
        if not selected:
            selected = allowed[:1] or ["Equivalence Partitioning"]
        aligned.append(
            {
                **row,
                "selected_methods": selected,
                "suggested_test_method": selected[0],
            }
        )
    return aligned


def _build_local_state_models(
    structured_requirements: list[StructuredRequirement],
    coverage_strategies: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    from .state_model_generation import _normalize_state_test_model

    strategy_by_requirement: dict[str, list[dict[str, Any]]] = {}
    for row in coverage_strategies:
        strategy_by_requirement.setdefault(str(row.get("requirement_id", "")), []).append(row)

    models: list[dict[str, Any]] = []
    for index, structured in enumerate(structured_requirements, start=1):
        requirement_id = structured.requirement.requirement_id
        coverage_rows = strategy_by_requirement.get(requirement_id, [])
        coverage_targets = [row["coverage_item_id"] for row in coverage_rows[:6]]
        criterion = _state_coverage_criterion(coverage_rows)
        model = _local_state_model_payload(structured, index, coverage_targets, criterion)
        models.append(_normalize_state_test_model(model, index, criterion))
    return models


def _state_model_cases_to_test_cases(
    state_models: list[dict[str, Any]],
    risk_scores: list[RiskScore],
    coverage_items: list[CoverageItem],
) -> list[TestCase]:
    risk_by_requirement = {risk.requirement_id: risk for risk in risk_scores}
    coverage_by_requirement: dict[str, list[str]] = {}
    for item in coverage_items:
        coverage_by_requirement.setdefault(item.requirement_id, []).append(item.item_id)

    cases: list[TestCase] = []
    for model in state_models:
        requirement_id = str(model.get("requirement_id", ""))
        risk = risk_by_requirement.get(requirement_id)
        related_targets = [
            target for target in model.get("coverage_targets", [])
            if target in coverage_by_requirement.get(requirement_id, [])
        ]
        if not related_targets:
            related_targets = coverage_by_requirement.get(requirement_id, [])[:4]
        for generated in model.get("generated_test_cases", []):
            case_priority = generated.get("test_priority") or (risk.priority if risk else "Medium")
            cases.append(
                TestCase(
                    test_id=str(generated.get("id") or f"TC-WB-{requirement_id}-{len(cases)+1:02d}"),
                    requirement_id=requirement_id,
                    title=str(generated.get("title") or "State-model sequence test"),
                    technique="State Transition Testing",
                    priority=case_priority,
                    coverage_item_ids=list(related_targets),
                    preconditions=list(generated.get("preconditions", [])),
                    steps=list(generated.get("test_steps", [])),
                    test_data={"state_sequence": list(generated.get("test_data", []))},
                    expected_result=str(generated.get("expected_result", "")),
                    traceability=f"{requirement_id} -> State Transition Testing -> {', '.join(related_targets[:4])}",
                    risk_id=risk.risk_id if risk else "",
                    risk_score=_bounded_score(risk.total_score + 8 if risk else 58),
                    automated=False,
                    skill_ids=["white-box-state-modeling"],
                    post_conditions=["System reaches the modeled target state or rejects the transition without corrupting state."],
                    test_level="System",
                    test_type="Functional",
                    execution_status="Not Run",
                )
            )
    return cases


def _build_test_oracles(test_cases: list[TestCase]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for case in test_cases:
        rows.append(
            {
                "id": f"ORACLE-{case.test_id}",
                "test_case_id": case.test_id,
                "requirement_id": case.requirement_id,
                "coverage_item_id": "; ".join(case.coverage_item_ids),
                "test_data": _stringify_test_data(case.test_data),
                "expected_result": case.expected_result,
                "oracle_basis": f"Expected result is derived from {case.requirement_id}, {case.technique}, and linked coverage items.",
                "confidence": "High" if case.priority == "High" and case.expected_result else "Medium",
                "review_required": not bool(str(case.expected_result).strip()),
            }
        )
    return rows


def _build_traceability_rows(
    coverage_items: list[CoverageItem],
    test_cases: list[TestCase],
    state_models: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    state_trace_by_coverage: dict[str, list[str]] = {}
    for model in state_models:
        generated_ids = [case.get("id", "") for case in model.get("generated_test_cases", []) if case.get("id")]
        for coverage_id in model.get("coverage_targets", []):
            state_trace_by_coverage.setdefault(coverage_id, []).extend(generated_ids)

    rows: list[dict[str, Any]] = []
    for item in coverage_items:
        linked_cases = [case.test_id for case in test_cases if item.item_id in case.coverage_item_ids]
        linked_state_cases = [case_id for case_id in state_trace_by_coverage.get(item.item_id, []) if case_id not in linked_cases]
        case_ids = [*linked_cases, *linked_state_cases]
        status = "Covered" if case_ids else "Uncovered"
        methods = sorted({case.technique for case in test_cases if item.item_id in case.coverage_item_ids})
        rows.append(
            {
                "requirement_id": item.requirement_id,
                "risk_id": item.risk_id,
                "coverage_item_id": item.item_id,
                "coverage_dimension": item.item_type,
                "test_method": "; ".join(methods) or item.coverage_criterion or "Not Selected",
                "test_case_ids": "; ".join(case_ids) or "None",
                "coverage_status": status,
                "test_point": item.description,
                "risk_score": item.risk_score,
            }
        )
    return rows


def _build_execution_results(
    test_cases: list[TestCase],
    optimized_test_cases: list[TestCase],
    test_oracles: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    optimized_ids = {case.test_id for case in optimized_test_cases}
    oracle_by_test_id = {row["test_case_id"]: row for row in test_oracles}
    return [
        {
            "test_case_id": case.test_id,
            "requirement_id": case.requirement_id,
            "risk_id": case.risk_id,
            "coverage_item_ids": "; ".join(case.coverage_item_ids),
            "test_method": case.technique,
            "test_priority": case.priority,
            "expected_result": case.expected_result,
            "oracle_id": oracle_by_test_id.get(case.test_id, {}).get("id", ""),
            "included_in_optimized_suite": case.test_id in optimized_ids,
            "execution_status": case.execution_status,
            "evidence_note": "Ready for pytest/Django test-client execution; legacy target-app dependencies may require Python 3.6/3.7.",
        }
        for case in test_cases
    ]


def _local_state_model_payload(
    structured: StructuredRequirement,
    index: int,
    coverage_targets: list[str],
    criterion: str,
) -> dict[str, Any]:
    requirement_id = structured.requirement.requirement_id
    title = structured.requirement.title or requirement_id
    states = [
        "Initial",
        "Request Received",
        "Validated",
        "Rejected",
        "State Updated",
    ]
    transitions = [
        {
            "id": f"TR-{requirement_id}-01",
            "from_state": "Initial",
            "event": "Submit request",
            "condition": "Required input and user context are present",
            "guard_expression": "request.is_valid_candidate == true",
            "to_state": "Request Received",
            "outcome": "request_accepted_for_validation",
            "expected_action": "The system starts server-side validation.",
            "transition_type": "normal",
            "priority": "High",
            "source": {"type": "requirement_model", "file": "target application", "method": title[:60], "line_range": "n/a"},
            "trace_status": "traced",
            "linked_requirement_ids": [requirement_id],
            "linked_coverage_target_ids": coverage_targets,
        },
        {
            "id": f"TR-{requirement_id}-02",
            "from_state": "Request Received",
            "event": "Validation succeeds",
            "condition": "Input classes and business preconditions are valid",
            "guard_expression": "form_or_action_valid == true",
            "to_state": "Validated",
            "outcome": "valid_request",
            "expected_action": "The expected business action is allowed.",
            "transition_type": "normal",
            "priority": "High",
            "source": {"type": "requirement_model", "file": "target application", "method": title[:60], "line_range": "n/a"},
            "trace_status": "traced",
            "linked_requirement_ids": [requirement_id],
            "linked_coverage_target_ids": coverage_targets,
        },
        {
            "id": f"TR-{requirement_id}-03",
            "from_state": "Request Received",
            "event": "Validation or authorization fails",
            "condition": "Input, role, method, or ownership precondition is invalid",
            "guard_expression": "form_or_action_valid == false",
            "to_state": "Rejected",
            "outcome": "rejected_request",
            "expected_action": "The system rejects the operation and does not corrupt persistent state.",
            "transition_type": "exception",
            "priority": "High",
            "source": {"type": "requirement_model", "file": "target application", "method": title[:60], "line_range": "n/a"},
            "trace_status": "traced",
            "linked_requirement_ids": [requirement_id],
            "linked_coverage_target_ids": coverage_targets,
        },
        {
            "id": f"TR-{requirement_id}-04",
            "from_state": "Validated",
            "event": "Persist expected action",
            "condition": "All guards are satisfied",
            "guard_expression": "state_change_allowed == true",
            "to_state": "State Updated",
            "outcome": "persistent_state_updated",
            "expected_action": "The stored state and response match the requirement's expected action.",
            "transition_type": "normal",
            "priority": "Medium",
            "source": {"type": "requirement_model", "file": "target application", "method": title[:60], "line_range": "n/a"},
            "trace_status": "traced",
            "linked_requirement_ids": [requirement_id],
            "linked_coverage_target_ids": coverage_targets,
        },
    ]
    sequences = [
        {
            "id": f"SEQ-{requirement_id}-01",
            "covered_states": ["Initial", "Request Received", "Validated", "State Updated"],
            "covered_transitions": [f"TR-{requirement_id}-01", f"TR-{requirement_id}-02", f"TR-{requirement_id}-04"],
            "sequence_steps": [
                "Prepare a valid user context and valid input data.",
                "Submit the request represented by the requirement.",
                "Verify that validation succeeds.",
                "Verify that the expected persistent state or response is produced.",
            ],
            "expected_result": "The normal path reaches State Updated and the observable result matches the requirement.",
            "test_priority": "High",
            "test_data": ["valid user context", "valid input class"],
            "sequence_type": "happy-path",
            "optimization_rationale": "Shortest sequence that covers the normal state-update path.",
        },
        {
            "id": f"SEQ-{requirement_id}-02",
            "covered_states": ["Initial", "Request Received", "Rejected"],
            "covered_transitions": [f"TR-{requirement_id}-01", f"TR-{requirement_id}-03"],
            "sequence_steps": [
                "Prepare an invalid input, invalid role, invalid HTTP method, or invalid ownership relation.",
                "Submit the request represented by the requirement.",
                "Verify that the system rejects the operation.",
                "Verify that no unintended persistent state change occurs.",
            ],
            "expected_result": "The exception path reaches Rejected and persistent state remains consistent.",
            "test_priority": "High",
            "test_data": ["invalid or unauthorized input class"],
            "sequence_type": "exception-path",
            "optimization_rationale": "Covers the primary guard-failure transition with a minimal sequence.",
        },
    ]
    return {
        "id": f"SM-{requirement_id}-{index:03d}",
        "requirement_id": requirement_id,
        "coverage_targets": coverage_targets,
        "model_kind": "state_transition_model",
        "model_scope": f"{requirement_id} - {title}",
        "modeling_layer": "Server-side business decision flow",
        "model_boundary": "Starts when the target view/action receives the request and ends after rejection or persistent-state update.",
        "states": states,
        "state_definitions": [
            {"id": "S0", "name": "Initial", "description": "No current request is being processed.", "state_type": "initial", "invariant": "No state change has started.", "evidence": "Precondition before request."},
            {"id": "S1", "name": "Request Received", "description": "The request has reached the server-side handler.", "state_type": "normal", "invariant": "Request data and user context are available.", "evidence": "View/action entry point."},
            {"id": "S2", "name": "Validated", "description": "Input, method, and business preconditions have passed.", "state_type": "normal", "invariant": "The business action is permitted.", "evidence": "Requirement conditions and expected actions."},
            {"id": "S3", "name": "Rejected", "description": "The request is denied or validation fails.", "state_type": "final", "invariant": "No unauthorized state change is committed.", "evidence": "Negative coverage and guard checks."},
            {"id": "S4", "name": "State Updated", "description": "The expected persistent or response state has been produced.", "state_type": "final", "invariant": "Observable state matches the oracle.", "evidence": "Expected action coverage."},
        ],
        "initial_state": "Initial",
        "final_states": ["Rejected", "State Updated"],
        "assumptions": ["The target application is deployed with an isolated test database.", "External services are either available or replaced by deterministic fixtures."],
        "model_type": "Mealy",
        "derived_from_code": False,
        "source_inputs": {"requirements": [requirement_id], "code_files": []},
        "transitions": transitions,
        "coverage_criterion": criterion,
        "generated_sequences": sequences,
        "generated_test_cases": [
            {
                "id": f"TC-WB-{requirement_id}-01",
                "source_sequence_id": f"SEQ-{requirement_id}-01",
                "requirement_id": requirement_id,
                "title": f"{requirement_id} normal state-update path",
                "preconditions": ["Target application is deployed", "Fixture data is reset"],
                "test_steps": sequences[0]["sequence_steps"],
                "test_data": sequences[0]["test_data"],
                "expected_result": sequences[0]["expected_result"],
                "test_priority": "High",
            },
            {
                "id": f"TC-WB-{requirement_id}-02",
                "source_sequence_id": f"SEQ-{requirement_id}-02",
                "requirement_id": requirement_id,
                "title": f"{requirement_id} guard-failure state path",
                "preconditions": ["Target application is deployed", "Fixture data is reset"],
                "test_steps": sequences[1]["sequence_steps"],
                "test_data": sequences[1]["test_data"],
                "expected_result": sequences[1]["expected_result"],
                "test_priority": "High",
            },
        ],
        "coverage_report": {
            "state_coverage": "100%",
            "transition_coverage": "100%",
            "covered_states": states,
            "covered_transitions": [transition["id"] for transition in transitions],
            "uncovered_states": [],
            "uncovered_transitions": [],
            "uncovered_reasons": [],
        },
    }


def _bounded_score(value: Any) -> int:
    try:
        score = int(round(float(value)))
    except (TypeError, ValueError):
        score = 50
    return max(0, min(100, score))


def _scale_1_to_5(value: Any) -> int:
    return max(1, min(5, int(round(_bounded_score(value) / 20)) or 1))


def _impact_boost_for_coverage(item: CoverageItem) -> int:
    text = f"{item.item_type} {item.name} {item.description} {item.coverage_criterion}".lower()
    if any(keyword in text for keyword in ["authorization", "owner", "permission", "vote", "accepted", "state", "security", "xss"]):
        return 5
    if any(keyword in text for keyword in ["condition", "boundary", "ajax", "post", "method"]):
        return 4
    return 3


def _priority_from_score(score: Any) -> str:
    normalized = _bounded_score(score)
    if normalized >= 75:
        return "High"
    if normalized >= 45:
        return "Medium"
    return "Low"


def _coverage_risk_rationale(item: CoverageItem, requirement_risk: RiskScore | None, priority: str) -> str:
    base = f"Coverage item type '{item.item_type}' is linked to {item.requirement_id}"
    if requirement_risk:
        base += f" and inherits {requirement_risk.risk_id or 'requirement risk'}"
    return f"{base}; priority is {priority} after considering coverage sensitivity and requirement risk."


def _black_box_methods_for_coverage(item: CoverageItem) -> list[str]:
    text = f"{item.item_type} {item.name} {item.description} {item.coverage_criterion} {item.data_range}".lower()
    methods: list[str] = []
    if any(keyword in text for keyword in ["boundary", "length", "range", "minimum", "maximum", "0-", "0.."]):
        methods.append("Boundary Value Analysis")
    if any(keyword in text for keyword in ["condition", "decision", "owner", "ajax", "post", "method", "if ", "when ", "accepted", "vote"]):
        methods.append("Decision Table Testing")
    if "equivalence" in text or "input field" in text or "partition" in text or not methods:
        methods.insert(0, "Equivalence Partitioning")
    return _unique_methods(methods)


def _white_box_criterion_for_coverage(item: CoverageItem) -> str:
    text = f"{item.item_type} {item.name} {item.description} {item.coverage_criterion}".lower()
    if any(keyword in text for keyword in ["state", "transition", "accepted", "repeated", "vote"]):
        return "All-Transition Coverage"
    if any(keyword in text for keyword in ["condition", "owner", "ajax", "post", "method"]):
        return "Risk-Path Coverage"
    return "All-State Coverage"


def _state_coverage_criterion(coverage_rows: list[dict[str, Any]]) -> str:
    criteria = [str(row.get("white_box_criterion", "")) for row in coverage_rows]
    if "All-Transition Coverage" in criteria:
        return "All-Transition Coverage"
    if "Risk-Path Coverage" in criteria:
        return "Risk-Path Coverage"
    return "All-State Coverage"


def _default_target_level(methods: list[str]) -> str:
    if "Boundary Value Analysis" in methods:
        return "Boundary min-1, min, max, max+1 where the data range is known"
    if "Decision Table Testing" in methods:
        return "All material rule columns and high-risk condition combinations"
    return "At least one valid and one invalid partition for each input or state class"


def _strategy_rationale(item: CoverageItem, selected_methods: list[str], target_level: str) -> str:
    return (
        f"{', '.join(selected_methods)} selected because coverage item '{item.item_id}' is a "
        f"{item.item_type} item. Target coverage: {target_level}."
    )


def _unique_methods(methods: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for method in methods:
        if method and method not in seen:
            seen.add(method)
            result.append(method)
    return result


def _stringify_test_data(value: Any) -> list[str]:
    if isinstance(value, dict):
        return [f"{key}: {item}" for key, item in value.items()]
    if isinstance(value, list):
        return [str(item) for item in value]
    text = str(value or "").strip()
    return [text] if text else []


def _build_prompt_design(ai_analysis: dict[str, object]) -> list[dict[str, Any]]:
    prompts = [
        {
            "stage": "Requirement structuring and coverage analysis",
            "skills": ["requirement-analysis", "risk-prioritization"],
            "goal": "Parse raw requirements into testable coverage items while assessing risk and priority.",
        },
        {
            "stage": "Testing technique selection and case generation",
            "skills": ["black-box-test-design"],
            "goal": "Select methods from coverage item characteristics and generate concrete test cases.",
        },
        {
            "stage": "Test oracle generation",
            "skills": ["oracle-generation"],
            "goal": "Synthesize executable expected results from test data, requirement semantics, and workflow context.",
        },
        {
            "stage": "Test suite optimization",
            "skills": ["suite-optimization"],
            "goal": "Prioritize and minimize the suite by risk and incremental coverage efficiency.",
        },
    ]
    if ai_analysis.get("status") == "fallback":
        prompts.append(
            {
                "stage": "Fallback note",
                "skills": [],
                "goal": f"Generation used the local deterministic fallback because: {ai_analysis.get('error', 'unknown')}",
            }
        )
    return prompts


def _build_result_analysis(
    structured_requirements: list[StructuredRequirement],
    strategies: list[Strategy],
    test_cases: list[TestCase],
    optimized_test_cases: list[TestCase],
) -> dict[str, Any]:
    coverage_lookup = {item.item_id: item for requirement in structured_requirements for item in requirement.coverage_items}
    covered_ids = {
        item_id
        for case in test_cases
        for item_id in case.coverage_item_ids
        if item_id in coverage_lookup
    }
    technique_counts: dict[str, int] = {}
    traceability_rows: list[dict[str, Any]] = []
    for case in test_cases:
        technique_counts[case.technique] = technique_counts.get(case.technique, 0) + 1
        traceability_rows.append(
            {
                "test_id": case.test_id,
                "requirement_id": case.requirement_id,
                "technique": case.technique,
                "coverage_item_ids": case.coverage_item_ids,
                "traceability": case.traceability,
            }
        )
    uncovered = [
        {
            "item_id": item_id,
            "requirement_id": item.requirement_id,
            "item_type": item.item_type,
            "name": item.name,
        }
        for item_id, item in coverage_lookup.items()
        if item_id not in covered_ids
    ]
    return {
        "coverage_items_total": len(coverage_lookup),
        "coverage_items_covered": len(covered_ids),
        "coverage_gap_count": len(uncovered),
        "uncovered_items": uncovered,
        "technique_counts": technique_counts,
        "strategy_map": [strategy.to_dict() for strategy in strategies],
        "traceability_matrix": traceability_rows,
        "optimized_suite_delta": len(test_cases) - len(optimized_test_cases),
    }


def _build_improvement_evidence(
    structured_requirements: list[StructuredRequirement],
    strategies: list[Strategy],
    test_cases: list[TestCase],
    coverage_overrides: dict[str, list[CoverageItem]],
    strategy_overrides: dict[str, Strategy],
    test_case_overrides: dict[str, TestCase],
    review_log: list[ReviewLogEntry],
) -> dict[str, Any]:
    added_coverage = sum(len(items) for items in coverage_overrides.values())
    revised_strategies = len(strategy_overrides)
    revised_cases = len(test_case_overrides)
    return {
        "review_entry_count": len(review_log),
        "added_or_replaced_coverage_items": added_coverage,
        "revised_strategies": revised_strategies,
        "revised_test_cases": revised_cases,
        "effective_new_test_cases": len(test_cases),
        "evidence_summary": [
            "The designer can review coverage items before strategies and tests are regenerated.",
            "A strategy revision changes selected test techniques and therefore changes downstream test cases.",
            "Designer-edited test cases are retained in the final export as evidence-based improvement.",
        ],
        "review_log_excerpt": [entry.to_dict() for entry in review_log[-8:]],
        "coverage_snapshot": [
            {
                "requirement_id": requirement.requirement.requirement_id,
                "coverage_item_count": len(requirement.coverage_items),
                "selected_techniques": next(
                    (strategy.techniques for strategy in strategies if strategy.requirement_id == requirement.requirement.requirement_id),
                    [],
                ),
            }
            for requirement in structured_requirements
        ],
    }
