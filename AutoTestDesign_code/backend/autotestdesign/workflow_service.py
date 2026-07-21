from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Iterable

from .id_utils import default_risk_id


ISO_BLACK_BOX_BASELINE = [
    "Equivalence Partitioning",
    "Boundary Value Analysis",
    "Decision Table Testing",
]

DEFAULT_DOCUMENT_LANGUAGE = "en-US"
CANONICAL_WORKFLOW_RULE = (
    "Requirements -> Risk Analysis -> Test Plan -> Overview Design -> "
    "Coverage / Black-box / Detailed Test Cases -> Traceability Matrix -> Export"
)


def generate_test_plan(
    structured_requirements: list[dict[str, Any]] | None = None,
    risk_analysis: list[dict[str, Any]] | None = None,
    target_module: str = "Bootcamp Q&A",
    designer_intent: str = "",
    raw_requirements: str = "",
    selected_techniques: list[str] | None = None,
    detailed_case_strategy: str = "solution1",
    language: str = DEFAULT_DOCUMENT_LANGUAGE,
) -> dict[str, Any]:
    """Generate the front-loaded Test Plan block."""
    structured = _normalize_rows(structured_requirements or [])
    risks = _normalize_rows(risk_analysis or [])
    techniques = _selected_document_techniques(selected_techniques)
    high_risks = [row for row in risks if _normalize_priority_text(_first_text(row, "priority", "test_priority")) == "High"]
    risk_ids = [_first_text(row, "risk_id") for row in risks if _first_text(row, "risk_id")]
    static_note = "No extra designer intent was provided; the plan is based on the target module, raw requirement input, and available workflow evidence."
    intent = designer_intent.strip() or static_note
    raw_note = raw_requirements.strip()
    source_basis = raw_note or "Designer intent, selected black-box techniques, and available requirement/risk evidence."
    stage_rows = _document_workflow_rows()
    return {
        "document_type": "Test Plan",
        "language": language or DEFAULT_DOCUMENT_LANGUAGE,
        "identifier": f"TP-{_slug_id(target_module)}-001",
        "title": "Test Plan",
        "plan_context": {
            "target_module": target_module,
            "designer_intent": intent,
            "source_basis": source_basis,
            "evidence_level": _evidence_level(structured, risks),
        },
        "scope": {
            "in_scope": _features_to_be_tested(structured),
            "out_of_scope": [
                "Business flows outside the selected module.",
                "Performance, load, browser compatibility, production deployment, and operations monitoring unless explicitly requested.",
                "Optional white-box modeling, oracle generation, and suite optimization are extensions rather than required plan scope.",
            ],
            "assumptions": [
                "The plan can be drafted before complete source-code details are available.",
                "Designer-reviewed requirement IDs and risk IDs are authoritative when present.",
                f"The AutoTestDesign workflow is fixed as {CANONICAL_WORKFLOW_RULE}.",
            ],
        },
        "test_basis": {
            "requirements_source": "Raw requirements, pasted text, uploaded CSV, or designer-entered requirement rows.",
            "risk_source": "Requirement-derived risk rows generated after requirement structuring.",
            "selected_techniques": techniques,
            "detailed_case_strategy": _strategy_label(detailed_case_strategy),
        },
        "test_strategy": {
            "approach": (
                "Testing uses a risk-driven black-box strategy. Requirements are structured first, risk analysis follows, "
                "then the Test Plan and front-loaded Overview Design set the design basis before coverage, black-box, and detailed tests are generated."
            ),
            "prioritization_rule": "High-priority risks and high-risk requirements drive coverage order and detailed-case review first.",
            "technique_use": f"Initial black-box design uses {', '.join(techniques)}; detailed tests default to {_strategy_label(detailed_case_strategy)}.",
        },
        "workflow_plan": stage_rows,
        "entry_criteria": [
            "Module scope and designer intent are identified.",
            "Raw requirements or structured requirement rows are available for the selected scope.",
            "Selected black-box techniques and detailed-case strategy are confirmed.",
        ],
        "exit_criteria": [
            "Every reviewed requirement has a stable requirement ID and risk linkage when risk data exists.",
            "Black-box cases, coverage items, coverage mappings, and detailed cases preserve traceability IDs.",
            "Result analysis identifies covered items, uncovered items, technique distribution, and residual gaps.",
        ],
        "suspension_resumption_criteria": [
            "Suspend testing when the target application, required test data, authentication context, or critical dependency cannot be established.",
            "Resume testing when the blocking condition is removed and test data plus authentication context are reproducible.",
        ],
        "deliverables": _plan_deliverables(),
        "environment_and_data_needs": [
            "Runnable Bootcamp target application.",
            "Isolated test database or resettable fixtures.",
            "Test client or harness that can represent authenticated, anonymous, owner, non-owner, AJAX, and non-AJAX contexts.",
        ],
        "roles_and_responsibilities": _plan_roles(),
        "schedule_model": _schedule_model(stage_rows),
        "risk_controls": _plan_risk_controls(high_risks, risk_ids),
        "review_and_approval": _review_and_approval_rows(),
    }


def generate_test_design_specification(
    structured_requirements: list[dict[str, Any]] | None = None,
    risk_analysis: list[dict[str, Any]] | None = None,
    coverage_items: list[dict[str, Any]] | None = None,
    coverage_mappings: list[dict[str, Any]] | None = None,
    detailed_test_cases: list[dict[str, Any]] | None = None,
    target_module: str = "Bootcamp Q&A",
    designer_intent: str = "",
    selected_techniques: list[str] | None = None,
    detailed_case_strategy: str = "solution1",
    language: str = DEFAULT_DOCUMENT_LANGUAGE,
) -> dict[str, Any]:
    """Generate the front-loaded Overview Design block."""
    structured = _normalize_rows(structured_requirements or [])
    risks = _normalize_rows(risk_analysis or [])
    coverage = _normalize_rows(coverage_items or [])
    mappings = _normalize_rows(coverage_mappings or [])
    detailed = _normalize_rows(detailed_test_cases or [])
    techniques = _selected_document_techniques(selected_techniques)
    risk_by_requirement = _risk_rows_by_requirement(risks)
    workflow_rows = _design_workflow_rows()
    objective = (
        "This overview design explains how structured requirements and risks are transformed into traceable test design evidence. "
        "It defines the dependency order, black-box technique usage, coverage model, detailed-case model, and traceability-analysis basis."
    )
    return {
        "document_type": "Overview Design",
        "language": language or DEFAULT_DOCUMENT_LANGUAGE,
        "identifier": f"TDS-{_slug_id(target_module)}-001",
        "title": "Overview Design",
        "design_context": {
            "target_module": target_module,
            "objective": objective,
            "designer_intent": designer_intent.strip() or "Generate complete test documentation from requirements to detailed test cases for the target module.",
            "workflow_rule": CANONICAL_WORKFLOW_RULE,
            "design_level": "Front-loaded overview design based on structured requirements and risk analysis.",
        },
        "design_scope": {
            "features_covered": _features_to_be_tested(structured),
            "requirement_ids": _requirement_ids(structured),
            "risk_ids": _risk_ids(risks),
        },
        "design_inputs": {
            "structured_requirement_count": len(structured),
            "risk_count": len(risks),
            "coverage_item_count": len(coverage),
            "coverage_mapping_count": len(mappings),
            "detailed_test_case_count": len(detailed),
            "selected_techniques": techniques,
        },
        "workflow_design": workflow_rows,
        "requirement_risk_trace": [
            {
                "requirement_id": _requirement_id_from_row(row, index),
                "risk_id": _first_text(risk_by_requirement.get(_requirement_id_from_row(row, index), {}), "risk_id"),
                "priority": _first_text(risk_by_requirement.get(_requirement_id_from_row(row, index), {}), "priority", "test_priority") or _first_text(row, "test_priority") or "Medium",
                "feature": _requirement_text_from_row(row),
                "design_response": _first_text(risk_by_requirement.get(_requirement_id_from_row(row, index), {}), "design_response") or "Generate risk-aligned black-box cases, coverage items, and detailed tests.",
            }
            for index, row in enumerate(structured, start=1)
        ],
        "technique_design": [
            {
                "technique": technique,
                "suitability": _technique_reason(technique),
                "coverage_dimension": _coverage_dimension_for_technique(technique),
                "output_label_prefix": _coverage_label_prefix(technique),
            }
            for technique in techniques
        ],
        "coverage_model": {
            "id_policy": "Coverage items use stable CI-style IDs and technique labels such as EP, BV, and DT.",
            "mapping_policy": "Coverage traceability will be stored in coverage_mappings and detailed_test_cases.covered_coverage_items, not inside black-box rows.",
            "coverage_item_count": len(coverage),
            "coverage_mapping_count": len(mappings),
            "required_fields": ["coverage_item_id", "requirement_id", "risk_id", "coverage_label", "test_point", "test_method", "source_test_case_ids"],
        },
        "detailed_case_model": {
            "mode": detailed_case_strategy or "solution1",
            "name": _strategy_label(detailed_case_strategy),
            "detailed_test_case_count": len(detailed),
            "generation_rule": "Detailed Test Case generation supports four named variants: Atomic Coverage Isolation and Maximum Isolation Suite keep one case per atomic coverage item; Optimized Coverage Suite and Balanced Coverage Suite may merge compatible items while preserving 100% coverage traceability.",
            "required_fields": ["test_case_id", "source_black_box_case_ids", "covered_coverage_items", "preconditions", "steps", "test_data", "expected_result", "isolation_strategy", "priority"],
        },
        "pass_fail_oracle_model": [
            "Each detailed test case must include preconditions, steps, test_data, and expected_result.",
            "Each detailed test case must reference source_black_box_case_ids and covered_coverage_items.",
            "Expected results should assert response, data state, authorization outcome, and business state where applicable.",
        ],
        "review_controls": [
            "Designer-reviewed requirement IDs, risk IDs, coverage IDs, and detailed test IDs must remain stable.",
            "Black-box rows must be reviewed before coverage identification so coverage is derived from complete candidate cases.",
            "Coverage gaps must be explained rather than silently omitted.",
        ],
        "result_analysis_model": {
            "basis": "Traceability analysis summarizes coverage rate, uncovered items, technique statistics, mapping matrix, and risk closure without inventing execution outcomes.",
            "input_artifacts": ["coverage_items", "coverage_mappings", "detailed_test_cases", "risk_analysis"],
            "must_not_invent": ["execution results", "defect status", "production pass rate"],
        },
        "assumptions_and_constraints": [
            "The selected target module is used as planning scope unless the request provides another module.",
            "The default detailed-case mode is Atomic Coverage Isolation for backward compatibility; Optimized Coverage Suite, Maximum Isolation Suite, and Balanced Coverage Suite are available as alternate detailed-test views.",
            "EP, BV, and DT are the default core black-box techniques; if one requirement does not fit a technique, the full requirement set should still include all three techniques.",
        ],
    }


def assemble_ieee829_document(
    test_plan: dict[str, Any] | None = None,
    test_design_specification: dict[str, Any] | None = None,
    structured_requirements: list[dict[str, Any]] | None = None,
    risk_analysis: list[dict[str, Any]] | None = None,
    black_box_test_cases: list[dict[str, Any]] | None = None,
    coverage_items: list[dict[str, Any]] | None = None,
    coverage_mappings: list[dict[str, Any]] | None = None,
    detailed_test_cases: list[dict[str, Any]] | None = None,
    all_detailed_solutions: dict[str, Any] | None = None,
    solution_summary: list[dict[str, Any]] | None = None,
    result_analysis: dict[str, Any] | None = None,
    target_module: str = "Bootcamp Q&A",
    designer_intent: str = "",
    raw_requirements: str = "",
    selected_techniques: list[str] | None = None,
    detailed_case_strategy: str = "solution1",
    language: str = DEFAULT_DOCUMENT_LANGUAGE,
) -> dict[str, Any]:
    """Assemble an integrated Markdown evidence document."""
    structured = _normalize_rows(structured_requirements or [])
    risks = _normalize_rows(risk_analysis or [])
    black_box = _normalize_rows(black_box_test_cases or [])
    coverage = _normalize_rows(coverage_items or [])
    mappings = _normalize_rows(coverage_mappings or [])
    detailed = _normalize_rows(detailed_test_cases or [])
    detailed_solutions = all_detailed_solutions if isinstance(all_detailed_solutions, dict) else {}
    solution_summaries = _normalize_rows(solution_summary or [])
    analysis = result_analysis if isinstance(result_analysis, dict) else analyze_test_results(coverage, detailed, black_box, mappings)
    plan = test_plan if isinstance(test_plan, dict) and test_plan else generate_test_plan(
        structured,
        risks,
        target_module=target_module,
        designer_intent=designer_intent,
        raw_requirements=raw_requirements,
        selected_techniques=selected_techniques,
        detailed_case_strategy=detailed_case_strategy,
        language=language,
    )
    design = test_design_specification if isinstance(test_design_specification, dict) and test_design_specification else generate_test_design_specification(
        structured,
        risks,
        coverage,
        mappings,
        detailed,
        target_module=target_module,
        designer_intent=designer_intent,
        selected_techniques=selected_techniques,
        detailed_case_strategy=detailed_case_strategy,
        language=language,
    )
    markdown = "\n\n".join(
        [
            "# Integrated Test Documentation",
            _markdown_test_plan(plan),
            _markdown_test_design(design),
            "## 3. Structured Requirements\n\n" + _markdown_table(
                ["Requirement ID", "Requirement", "Input Fields", "Conditions", "Expected Action"],
                [
                    [
                        _requirement_id_from_row(row, index),
                        _requirement_text_from_row(row),
                        _first_text(row, "input_fields"),
                        _first_text(row, "data_ranges", "conditions"),
                        _first_text(row, "expected_action", "expected_actions"),
                    ]
                    for index, row in enumerate(structured, start=1)
                ],
            ),
            "## 4. Risk Analysis\n\n" + _markdown_table(
                ["Risk ID", "Requirement ID", "Area", "Requirement-Derived Risk Statement", "L", "I", "Score", "Priority", "Design Response"],
                [
                    [
                        _first_text(row, "risk_id"),
                        _first_text(row, "requirement", "requirement_id"),
                        _first_text(row, "area", "risk_category"),
                        _first_text(row, "risk_statement", "rationale"),
                        _first_text(row, "likelihood", "l"),
                        _first_text(row, "impact", "i"),
                        _first_text(row, "score", "risk_score"),
                        _first_text(row, "priority", "test_priority"),
                        _first_text(row, "design_response"),
                    ]
                    for row in risks
                ],
            ),
            "## 5. Black-Box Test Case Generation\n\n" + _markdown_table(
                ["Case ID", "Case Name", "Requirement ID", "Risk ID", "Technique", "Priority", "Input", "Expected Result"],
                [
                    [
                        _first_text(row, "case_id", "id"),
                        _first_text(row, "case_name", "title"),
                        _first_text(row, "req", "requirement_id"),
                        _first_text(row, "risk", "risk_id"),
                        _first_text(row, "technique", "test_method"),
                        _first_text(row, "priority", "test_priority"),
                        _first_text(row, "input", "test_data"),
                        _first_text(row, "expected_result"),
                    ]
                    for row in black_box
                ],
            ),
            "## 6. Coverage Identification and Mapping\n\n### 6.1 Atomic Coverage Items\n\n" + _markdown_table(
                ["Coverage ID", "Label", "Technique", "Source Black-Box Cases", "Coverage Item", "Requirement ID", "Risk ID", "Coverage Dimension", "Coverage Status"],
                [
                    [
                        _first_text(row, "coverage_id", "id"),
                        _first_text(row, "coverage_label"),
                        _first_text(row, "method", "suggested_test_method"),
                        ", ".join(_as_list(row.get("source_test_case_ids") or row.get("linked_test_cases"))),
                        _first_text(row, "coverage_item", "test_point"),
                        _first_text(row, "requirement", "requirement_id"),
                        _first_text(row, "risk", "risk_id"),
                        _first_text(row, "coverage_dimension"),
                        _first_text(row, "coverage_status"),
                    ]
                    for row in coverage
                ],
            )
            + "\n\n### 6.2 Black-Box Case to Coverage Mapping\n\n"
            + _markdown_table(
                ["Coverage ID", "Label", "Technique", "Mapped Black-Box Case IDs", "Coverage Status"],
                [
                    [
                        _first_text(row, "coverage_id"),
                        _first_text(row, "coverage_label"),
                        _first_text(row, "technique"),
                        ", ".join(_as_list(row.get("test_case_ids"))),
                        _first_text(row, "coverage_status"),
                    ]
                    for row in mappings
                ],
            ),
            _markdown_detailed_test_solutions(detailed, detailed_solutions, solution_summaries),
            _markdown_result_analysis(analysis),
        ]
    )
    return {
        "title": "Integrated Test Documentation",
        "format": "Test Documentation",
        "language": language or DEFAULT_DOCUMENT_LANGUAGE,
        "markdown": markdown,
        "sections": [
            "Test Plan",
            "Overview Design",
            "Structured Requirements",
            "Risk Analysis",
            "Black-Box Test Cases",
            "Coverage Identification and Mapping",
            "Detailed Test Case Solutions",
            "Result Analysis / Test Summary",
        ],
    }


def score_requirement_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return the document-aligned requirement-risk table used by the web workflow."""
    normalized = _normalize_rows(rows)
    scored: list[dict[str, Any]] = []
    for index, row in enumerate(normalized, start=1):
        requirement_id = _first_text(row, "requirement_id", "id") or f"REQ-{index:03d}"
        requirement_text = _first_text(row, "requirement", "requirement_description", "raw_text", "description")
        likelihood = _risk_likelihood(row)
        impact = _risk_impact(row)
        score = likelihood * impact
        priority = _priority_from_matrix_score(score)
        area = _first_text(row, "area", "risk_category") or _risk_category(row)
        risk_id = _first_text(row, "risk_id") or default_risk_id(requirement_id, index)
        statement = _first_text(row, "risk_statement", "requirement_derived_risk_statement") or _risk_statement(requirement_text, area)
        response = _first_text(row, "design_response") or _design_response(area, priority)
        scored.append(
            {
                "risk_id": risk_id,
                "requirement": requirement_id,
                "area": area,
                "risk_statement": statement,
                "likelihood": likelihood,
                "impact": impact,
                "score": score,
                "priority": priority,
                "design_response": response,
                # Legacy aliases retained for existing pages/export helpers.
                "requirement_id": requirement_id,
                "risk_score": score,
                "test_priority": priority,
                "risk_category": area,
                "rationale": statement,
                "residual_risk": _first_text(row, "residual_risk") or _residual_risk(priority),
            }
        )
    return scored


def identify_coverage_items(
    rows: list[dict[str, Any]],
    risk_rows: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Create deterministic coverage items when the remote skill is unavailable."""
    normalized = _normalize_rows(rows)
    risk_by_requirement = {
        _first_text(risk, "requirement", "requirement_id"): risk
        for risk in _normalize_rows(risk_rows or [])
        if _first_text(risk, "requirement", "requirement_id")
    }
    coverage_items: list[dict[str, Any]] = []
    coverage_index = 1
    for req_index, row in enumerate(normalized, start=1):
        requirement_id = _first_text(row, "requirement_id", "id") or f"REQ-{req_index:03d}"
        risk_row = risk_by_requirement.get(requirement_id, {})
        risk_id = _first_text(risk_row, "risk_id") or _first_text(row, "risk_id") or default_risk_id(requirement_id, req_index)
        score = _score_from_row(risk_row or row, default=55)
        priority = _first_text(risk_row, "priority", "test_priority") or _first_text(row, "test_priority", "priority") or _priority_from_score(score)
        description = _first_text(row, "requirement", "requirement_description", "raw_text", "description")
        candidates = _coverage_candidates(row, description)
        for candidate in candidates:
            method = _preferred_method(
                _select_methods_for_text(candidate["text"], candidate["dimension"], score),
                candidate["text"],
                candidate["dimension"],
            )
            coverage_id = f"CI-{coverage_index:03d}"
            coverage_items.append(
                {
                    "coverage_id": coverage_id,
                    "coverage_item": candidate["text"],
                    "method": method,
                    "requirement": requirement_id,
                    "risk": risk_id,
                    # Legacy aliases retained for existing pages/export helpers.
                    "id": coverage_id,
                    "requirement_id": requirement_id,
                    "risk_id": risk_id,
                    "test_point": candidate["text"],
                    "coverage_dimension": candidate["dimension"],
                    "risk_score": score,
                    "suggested_test_method": method,
                    "test_priority": priority,
                    "coverage_status": "Uncovered",
                    "linked_test_cases": [],
                    "coverage_criterion": method,
                    "target_coverage_level": "At least one reviewed test case covers this item.",
                    "parent_item_id": "",
                }
            )
            coverage_index += 1
    return coverage_items


def score_coverage_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return the coverage-risk table with likelihood, impact and priority."""
    normalized = _normalize_rows(rows)
    scored: list[dict[str, Any]] = []
    for index, row in enumerate(normalized, start=1):
        coverage_item_id = _first_text(row, "id", "item_id", "coverage_item_id") or f"CI-{index:03d}"
        score = _score_from_row(row, default=50)
        text = " ".join(
            [
                _first_text(row, "test_point", "description", "requirement_description"),
                _first_text(row, "coverage_dimension", "item_type"),
            ]
        )
        likelihood = max(1, min(5, round(score / 20) or 1))
        if _matches(text, "owner", "permission", "vote", "accept", "auth", "session", "xss", "script", "ajax", "post"):
            impact = 5
        elif _matches(text, "boundary", "range", "length", "state", "transition", "method"):
            impact = 4
        else:
            impact = 3
        priority = _first_text(row, "test_priority", "priority") or _priority_from_score(score)
        scored.append(
            {
                "coverage_item_id": coverage_item_id,
                "requirement_id": _first_text(row, "requirement_id", "req_id"),
                "risk_id": _first_text(row, "risk_id") or default_risk_id(_first_text(row, "requirement_id", "req_id"), index),
                "likelihood": likelihood,
                "impact": impact,
                "score": score,
                "matrix_score": likelihood * impact,
                "priority": priority,
                "rationale": _first_text(row, "risk_rationale", "rationale")
                or "Coverage risk inherits requirement risk and is adjusted by the coverage dimension and business sensitivity.",
            }
        )
    return scored


def select_coverage_strategies(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Assign black-box methods and white-box criteria at coverage-item level."""
    normalized = _normalize_rows(rows)
    strategies: list[dict[str, Any]] = []
    for index, row in enumerate(normalized, start=1):
        coverage_item_id = _first_text(row, "coverage_id", "id", "item_id", "coverage_item_id") or f"CI-{index:03d}"
        risk_score = _score_from_row(row, default=50)
        text = " ".join(
            [
                _first_text(row, "coverage_item", "test_point", "description", "requirement_description"),
                _first_text(row, "coverage_dimension", "item_type"),
            ]
        )
        explicit_methods = _as_list(row.get("selected_methods") or row.get("techniques") or row.get("method"))
        selected_methods = explicit_methods or _select_methods_for_text(
            text,
            _first_text(row, "coverage_dimension", "item_type"),
            risk_score,
        )
        coverage_criterion = _first_text(row, "coverage_criterion") or selected_methods[0]
        selected_method = selected_methods[0]
        strategies.append(
            {
                "coverage_id": coverage_item_id,
                "requirement": _first_text(row, "requirement", "requirement_id", "req_id"),
                "risk": _first_text(row, "risk", "risk_id"),
                "coverage_point": text,
                "selected_method": selected_method,
                "criterion": coverage_criterion,
                "target_coverage_level": _first_text(row, "target_coverage_level")
                or "At least one generated and reviewed test case covers this coverage item.",
                # Legacy aliases retained for existing pages/export helpers.
                "strategy_id": f"STR-{coverage_item_id}",
                "coverage_item_id": coverage_item_id,
                "requirement_id": _first_text(row, "requirement", "requirement_id", "req_id"),
                "risk_id": _first_text(row, "risk", "risk_id"),
                "risk_score": risk_score,
                "test_priority": _first_text(row, "test_priority", "priority") or _priority_from_score(risk_score),
                "coverage_dimension": _first_text(row, "coverage_dimension", "item_type"),
                "selected_methods": selected_methods,
                "suggested_test_method": _first_text(row, "suggested_test_method", "test_method", "technique") or selected_method,
                "coverage_criterion": coverage_criterion,
                "white_box_criterion": "All-Transition Coverage"
                if _matches(text, "state", "transition", "accepted", "vote", "lifecycle")
                else "All-State Coverage",
                "selection_rationale": "The strategy is selected from ISO/IEC/IEEE 29119-4 techniques according to risk, input boundaries, state behavior, and decision complexity.",
            }
        )
    return strategies


def generate_black_box_cases(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Generate deterministic black-box cases from coverage items for local demos."""
    cases: list[dict[str, Any]] = []
    case_index = 1
    for item in _normalize_rows(rows):
        coverage_item_id = _first_text(item, "coverage_id", "id", "coverage_item_id", "item_id")
        requirement_id = _first_text(item, "requirement", "requirement_id", "req_id")
        risk_id = _first_text(item, "risk", "risk_id")
        risk_score = _score_from_row(item, default=50)
        priority = _first_text(item, "test_priority", "priority") or _priority_from_score(risk_score)
        methods = _as_list(item.get("selected_method") or item.get("selected_methods") or item.get("techniques")) or [
            _first_text(item, "method", "suggested_test_method", "test_method", "technique") or "Equivalence Partitioning"
        ]
        for method in methods:
            title, data, expected = _case_template_for_method(method, item)
            case_id = f"TC-{case_index:03d}"
            cases.append(
                {
                    "case_id": case_id,
                    "case_name": title,
                    "req": requirement_id,
                    "risk": risk_id,
                    "coverage": coverage_item_id,
                    "technique": method,
                    "priority": priority,
                    "input": " | ".join(data),
                    "expected_result": expected,
                    # Legacy aliases retained for existing pages/export helpers.
                    "id": case_id,
                    "requirement_id": requirement_id,
                    "risk_id": risk_id,
                    "coverage_item_id": coverage_item_id,
                    "test_method": method,
                    "title": title,
                    "preconditions": ["Target application is deployed", "Test database is reset to a known state"],
                    "test_steps": [
                        "Prepare the test data and user state described by the case.",
                        "Execute the Bootcamp Q&A action represented by the coverage item.",
                        "Record the response and relevant database state.",
                    ],
                    "test_data": data,
                    "expected_result": expected,
                    "test_priority": priority,
                    "post_conditions": ["Application state remains consistent with the expected result"],
                    "test_level": "System",
                    "test_type": "Functional",
                    "execution_status": "Not Run",
                    "risk_score": risk_score,
                }
            )
            case_index += 1
    return cases


def generate_black_box_cases_from_requirements(
    structured_requirements: list[dict[str, Any]],
    risk_analysis: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Generate initial black-box cases from requirements and risks.

    The main workflow deliberately generates these cases before coverage
    identification, so black-box cases must not carry coverage item IDs.
    """
    requirements = _normalize_rows(structured_requirements)
    risk_by_requirement = _risk_rows_by_requirement(risk_analysis or [])
    cases: list[dict[str, Any]] = []
    case_index = 1
    for req_index, row in enumerate(requirements, start=1):
        requirement_id = _requirement_id_from_row(row, req_index)
        requirement_text = _requirement_text_from_row(row)
        risk_row = risk_by_requirement.get(requirement_id, {})
        risk_id = _first_text(risk_row, "risk_id") or _first_text(row, "risk_id") or default_risk_id(requirement_id, req_index)
        risk_score = _score_from_row(risk_row or row, default=55)
        priority = _first_text(risk_row, "priority", "test_priority") or _first_text(row, "test_priority", "priority") or _priority_from_score(risk_score)

        for technique in ISO_BLACK_BOX_BASELINE:
            title, data, expected = _case_details_for_requirement_method(technique, row, requirement_text)
            case_id = f"TC-{case_index:03d}"
            steps = _case_steps_for_method(technique, requirement_text)
            preconditions = _case_preconditions_for_requirement(row)
            cases.append(
                {
                    "case_id": case_id,
                    "case_name": title,
                    "req": requirement_id,
                    "risk": risk_id,
                    "technique": technique,
                    "priority": priority,
                    "input": " | ".join(data),
                    "expected_result": expected,
                    # Legacy aliases retained for existing pages/export helpers.
                    "id": case_id,
                    "requirement_id": requirement_id,
                    "risk_id": risk_id,
                    "test_method": technique,
                    "title": title,
                    "preconditions": preconditions,
                    "test_steps": steps,
                    "steps": steps,
                    "test_data": data,
                    "expected_result": expected,
                    "test_priority": priority,
                    "post_conditions": ["Application state and response remain consistent with the expected result."],
                    "test_level": "System",
                    "test_type": "Functional",
                    "execution_status": "Not Run",
                    "risk_score": risk_score,
                }
            )
            case_index += 1
    return cases


def identify_coverage_items_from_black_box_cases(
    black_box_test_cases: list[dict[str, Any]],
    structured_requirements: list[dict[str, Any]] | None = None,
    risk_analysis: list[dict[str, Any]] | None = None,
) -> dict[str, list[dict[str, Any]]]:
    """Identify coverage items after initial black-box generation.

    Coverage IDs stay compatible with the existing ``CI-###`` schema while the
    technique-specific ``coverage_label`` exposes EP/BV/DT-style mappings.
    """
    cases = _normalize_rows(black_box_test_cases)
    requirements_by_id = {
        _requirement_id_from_row(row, index): row
        for index, row in enumerate(_normalize_rows(structured_requirements or []), start=1)
    }
    risk_by_requirement = _risk_rows_by_requirement(risk_analysis or [])
    coverage_items: list[dict[str, Any]] = []
    coverage_mappings: list[dict[str, Any]] = []
    updated_cases: list[dict[str, Any]] = []
    coverage_index = 1
    label_counts: dict[str, int] = {}

    for case_index, original_case in enumerate(cases, start=1):
        case = dict(original_case)
        case_id = _first_text(case, "case_id", "id", "test_id", "test_case_id") or f"TC-{case_index:03d}"
        requirement_id = _first_text(case, "req", "requirement_id", "req_id")
        requirement_row = requirements_by_id.get(requirement_id, {})
        risk_row = risk_by_requirement.get(requirement_id, {})
        risk_id = _first_text(case, "risk", "risk_id") or _first_text(risk_row, "risk_id") or default_risk_id(requirement_id, case_index)
        risk_score = _score_from_row(case if _first_text(case, "risk_score", "score") else risk_row or requirement_row, default=55)
        priority = _first_text(case, "priority", "test_priority") or _first_text(risk_row, "priority", "test_priority") or _priority_from_score(risk_score)
        technique = _normalize_iso_technique(_first_text(case, "technique", "test_method", "method"))
        coverage_id = f"CI-{coverage_index:03d}"
        coverage_index += 1
        label_prefix = _coverage_label_prefix(technique)
        label_counts[label_prefix] = label_counts.get(label_prefix, 0) + 1
        coverage_label = _first_text(case, "coverage_label") or f"{label_prefix}-{label_counts[label_prefix]:03d}"
        coverage_text = _coverage_item_text_from_case(case, requirement_row)
        coverage_dimension = _coverage_dimension_for_technique(technique)

        item = {
            "coverage_id": coverage_id,
            "coverage_label": coverage_label,
            "coverage_item": coverage_text,
            "method": technique,
            "requirement": requirement_id,
            "risk": risk_id,
            "source_test_case_ids": [case_id],
            "coverage_dimension": coverage_dimension,
            "coverage_status": "Covered",
            # Legacy aliases retained for existing pages/export helpers.
            "id": coverage_id,
            "requirement_id": requirement_id,
            "risk_id": risk_id,
            "test_point": coverage_text,
            "risk_score": risk_score,
            "suggested_test_method": technique,
            "test_priority": priority,
            "linked_test_cases": [case_id],
            "coverage_criterion": technique,
            "target_coverage_level": _target_level_for_technique(technique),
            "parent_item_id": "",
        }
        mapping = {
            "coverage_id": coverage_id,
            "coverage_label": coverage_label,
            "test_case_ids": [case_id],
            "technique": technique,
            "coverage_status": "Covered",
        }

        case["case_id"] = case_id
        case["id"] = case_id
        case["req"] = requirement_id
        case["requirement_id"] = requirement_id
        case["risk"] = risk_id
        case["risk_id"] = risk_id
        case["technique"] = technique
        case["test_method"] = technique
        case["priority"] = priority
        case["test_priority"] = priority
        case["risk_score"] = risk_score

        coverage_items.append(item)
        coverage_mappings.append(mapping)
        updated_cases.append(case)

    return {
        "coverage_items": coverage_items,
        "coverage_mappings": coverage_mappings,
        "black_box_test_cases": updated_cases,
    }


def generate_detailed_test_cases(
    black_box_test_cases: list[dict[str, Any]],
    coverage_items: list[dict[str, Any]],
    mode: str = "solution1",
    coverage_mappings: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Generate executable detailed cases from black-box cases and coverage items."""
    cases = _normalize_rows(black_box_test_cases)
    records = _detailed_coverage_records(cases, coverage_items, coverage_mappings or [])
    normalized_mode = _normalize_solution_mode(mode)
    if normalized_mode in {"solution1", "solution3"}:
        return _generate_atomic_detailed_test_cases(records, normalized_mode)
    if normalized_mode == "solution2":
        return _generate_grouped_detailed_test_cases(records, normalized_mode, chunk_size=8)
    return _generate_grouped_detailed_test_cases(records, normalized_mode, chunk_size=3)


def build_detailed_solution_bundle(
    black_box_test_cases: list[dict[str, Any]],
    coverage_items: list[dict[str, Any]],
    coverage_mappings: list[dict[str, Any]] | None = None,
    selected_mode: str = "solution1",
) -> dict[str, Any]:
    """Build all detailed-test solution variants and expose one selected variant."""
    selected_solution = _normalize_solution_mode(selected_mode)
    all_solutions: dict[str, dict[str, Any]] = {}
    for mode in ("solution1", "solution2", "solution3", "solution4"):
        test_cases = generate_detailed_test_cases(
            black_box_test_cases,
            coverage_items,
            mode=mode,
            coverage_mappings=coverage_mappings or [],
        )
        summary = _solution_summary(mode, test_cases, coverage_items)
        all_solutions[mode] = {
            "mode": mode,
            "name": _solution_name(mode),
            "test_cases": test_cases,
            "summary": summary,
        }
    return {
        "selected_solution": selected_solution,
        "detailed_test_cases": all_solutions[selected_solution]["test_cases"],
        "all_solutions": all_solutions,
        "solution_summary": [all_solutions[mode]["summary"] for mode in ("solution1", "solution2", "solution3", "solution4")],
    }


def _normalize_solution_mode(mode: str) -> str:
    text = str(mode or "solution1").strip().lower().replace("-", "").replace("_", "")
    aliases = {
        "s1": "solution1",
        "solution1": "solution1",
        "one": "solution1",
        "s2": "solution2",
        "solution2": "solution2",
        "optimized": "solution2",
        "optimize": "solution2",
        "minimal": "solution2",
        "s3": "solution3",
        "solution3": "solution3",
        "isolated": "solution3",
        "isolation": "solution3",
        "bestisolate": "solution3",
        "s4": "solution4",
        "solution4": "solution4",
        "balanced": "solution4",
        "balance": "solution4",
    }
    return aliases.get(text, "solution1")


def _detailed_coverage_records(
    black_box_cases: list[dict[str, Any]],
    coverage_items: list[dict[str, Any]],
    coverage_mappings: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    case_by_id = {
        _first_text(case, "case_id", "id", "test_id", "test_case_id"): case
        for case in black_box_cases
        if _first_text(case, "case_id", "id", "test_id", "test_case_id")
    }
    mapping_by_id = {
        _first_text(mapping, "coverage_id", "id", "coverage_item_id"): mapping
        for mapping in _normalize_rows(coverage_mappings)
        if _first_text(mapping, "coverage_id", "id", "coverage_item_id")
    }
    records: list[dict[str, Any]] = []
    for index, item in enumerate(_normalize_rows(coverage_items), start=1):
        coverage_id = _first_text(item, "coverage_id", "id", "coverage_item_id", "item_id") or f"CI-{index:03d}"
        mapping = mapping_by_id.get(coverage_id, {})
        source_ids = _unique(
            [
                *_as_list(mapping.get("test_case_ids") or mapping.get("source_test_case_ids")),
                *_as_list(item.get("source_test_case_ids") or item.get("linked_test_cases")),
            ]
        )
        source_cases = [case_by_id[source_id] for source_id in source_ids if source_id in case_by_id]
        requirement_id = _first_text(item, "requirement", "requirement_id", "req_id") or _first_text(source_cases[0] if source_cases else {}, "req", "requirement_id", "req_id")
        technique = _normalize_iso_technique(
            _first_text(item, "method", "suggested_test_method", "test_method", "technique", "coverage_criterion")
            or _first_text(mapping, "technique")
        )
        records.append(
            {
                "coverage_id": coverage_id,
                "coverage_label": _first_text(item, "coverage_label") or _first_text(mapping, "coverage_label"),
                "coverage_item": _first_text(item, "coverage_item", "test_point", "description", "name"),
                "coverage_dimension": _first_text(item, "coverage_dimension"),
                "requirement_id": requirement_id,
                "risk_id": _first_text(item, "risk", "risk_id") or _first_text(source_cases[0] if source_cases else {}, "risk", "risk_id"),
                "technique": technique,
                "priority": _highest_priority(
                    [
                        _first_text(item, "priority", "test_priority"),
                        *[_first_text(case, "priority", "test_priority") for case in source_cases],
                    ]
                ),
                "source_black_box_case_ids": source_ids,
                "source_cases": source_cases,
                "source_inputs": _unique(_first_text(case, "input") for case in source_cases),
                "expected_results": _unique(_first_text(case, "expected_result", "expected") for case in source_cases),
            }
        )
    return sorted(records, key=lambda row: _coverage_sort_key(row["coverage_id"]))


def _generate_atomic_detailed_test_cases(records: list[dict[str, Any]], mode: str) -> list[dict[str, Any]]:
    cases: list[dict[str, Any]] = []
    for index, record in enumerate(records, start=1):
        detail_id = f"DTC-S{mode[-1]}-{index:03d}"
        cases.append(_detailed_case_from_records(detail_id, [record], mode))
    return cases


def _generate_grouped_detailed_test_cases(records: list[dict[str, Any]], mode: str, chunk_size: int) -> list[dict[str, Any]]:
    grouped: dict[str, list[dict[str, Any]]] = {}
    for record in records:
        key = _first_text(record, "requirement_id") or "UNSCOPED"
        grouped.setdefault(key, []).append(record)

    cases: list[dict[str, Any]] = []
    detail_index = 1
    for key in sorted(grouped):
        for chunk in _chunks(grouped[key], chunk_size):
            detail_id = f"DTC-S{mode[-1]}-{detail_index:03d}"
            cases.append(_detailed_case_from_records(detail_id, chunk, mode))
            detail_index += 1
    return cases


def _detailed_case_from_records(detail_id: str, records: list[dict[str, Any]], mode: str) -> dict[str, Any]:
    coverage_ids = _unique(record["coverage_id"] for record in records)
    coverage_labels = _unique(record["coverage_label"] for record in records if record.get("coverage_label"))
    source_ids = _unique(source_id for record in records for source_id in record.get("source_black_box_case_ids", []))
    requirement_ids = _unique(record["requirement_id"] for record in records if record.get("requirement_id"))
    techniques = _unique(record["technique"] for record in records if record.get("technique"))
    coverage_texts = _unique(record["coverage_item"] for record in records if record.get("coverage_item"))
    expected_results = _unique(result for record in records for result in record.get("expected_results", []))
    source_inputs = _unique(source_input for record in records for source_input in record.get("source_inputs", []))
    solution_name = _solution_name(mode)
    if not expected_results:
        expected_results = [f"The system satisfies the covered items: {', '.join(coverage_labels or coverage_ids)}."]
    return {
        "test_case_id": detail_id,
        "title": f"{solution_name} detailed test for {', '.join(coverage_labels or coverage_ids)}",
        "source_black_box_case_ids": source_ids,
        "covered_coverage_items": coverage_ids,
        "preconditions": [
            "Target application is deployed",
            _solution_precondition(mode),
        ],
        "steps": [
            f"Prepare data for coverage items: {', '.join(coverage_labels or coverage_ids)}.",
            "Execute the mapped source black-box scenario or compatible scenario group.",
            "Assert the response, validation result, and relevant persisted state for every covered item.",
        ],
        "test_data": {
            "source_inputs": source_inputs,
            "coverage_labels": coverage_labels,
            "coverage_items": coverage_texts,
        },
        "expected_result": " | ".join(expected_results),
        "isolation_strategy": _solution_isolation_strategy(mode),
        "priority": _highest_priority(record.get("priority") for record in records),
        "id": detail_id,
        "requirement_id": " | ".join(requirement_ids),
        "coverage_item_id": " | ".join(coverage_ids),
        "test_method": " | ".join(techniques),
        "test_priority": _highest_priority(record.get("priority") for record in records),
        "execution_status": "Not Run",
    }


def _solution_summary(mode: str, test_cases: list[dict[str, Any]], coverage_items: list[dict[str, Any]]) -> dict[str, Any]:
    total_coverage = len(_normalize_rows(coverage_items))
    covered_ids = set(
        coverage_id
        for test_case in test_cases
        for coverage_id in _as_list(test_case.get("covered_coverage_items") or test_case.get("coverage_item_id"))
    )
    average_density = round((len(covered_ids) / len(test_cases)), 2) if test_cases else 0.0
    coverage_rate = round((len(covered_ids) / total_coverage) * 100, 2) if total_coverage else 0.0
    return {
        "mode": mode,
        "name": _solution_name(mode),
        "test_case_count": len(test_cases),
        "coverage_item_count": len(covered_ids),
        "total_coverage_items": total_coverage,
        "coverage_rate": coverage_rate,
        "average_coverage_density": average_density,
        "isolation_level": _solution_isolation_level(mode),
    }


def _solution_name(mode: str) -> str:
    return {
        "solution1": "Atomic Coverage Isolation",
        "solution2": "Optimized Coverage Suite",
        "solution3": "Maximum Isolation Suite",
        "solution4": "Balanced Coverage Suite",
    }.get(mode, "Atomic Coverage Isolation")


def _solution_precondition(mode: str) -> str:
    if mode == "solution2":
        return "Compatible coverage items may share one prepared fixture when failure localization remains acceptable"
    if mode == "solution3":
        return "Test fixture is reset for this single atomic coverage item"
    if mode == "solution4":
        return "Coverage items are grouped only when preconditions and assertions remain closely related"
    return "Test fixture is isolated for this atomic coverage item"


def _solution_isolation_strategy(mode: str) -> str:
    if mode == "solution2":
        return "Optimized Coverage Suite: one scenario covers multiple compatible coverage items while preserving 100% coverage."
    if mode == "solution3":
        return "Maximum Isolation Suite: exactly one atomic coverage item is covered by this detailed test case."
    if mode == "solution4":
        return "Balanced Coverage Suite: grouped by requirement and compatible behavior while preserving clear failure localization."
    return "Atomic Coverage Isolation: one detailed test case is isolated for exactly one atomic coverage item."


def _solution_isolation_level(mode: str) -> str:
    return {
        "solution1": "Highest",
        "solution2": "Medium",
        "solution3": "Highest",
        "solution4": "High",
    }.get(mode, "Highest")


def _coverage_sort_key(coverage_id: str) -> tuple[str, int]:
    prefix, _, suffix = coverage_id.partition("-")
    try:
        return (prefix, int(suffix))
    except ValueError:
        return (coverage_id, 0)


def _generate_solution1_detailed_test_cases(
    black_box_cases: list[dict[str, Any]],
    coverage_by_id: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    case_by_id = {
        _first_text(case, "case_id", "id", "test_id", "test_case_id"): case
        for case in black_box_cases
        if _first_text(case, "case_id", "id", "test_id", "test_case_id")
    }
    detailed_cases: list[dict[str, Any]] = []
    for index, (coverage_id, coverage_item) in enumerate(coverage_by_id.items(), start=1):
        source_ids = _as_list(coverage_item.get("source_test_case_ids") or coverage_item.get("linked_test_cases"))
        source_cases = [case_by_id[source_id] for source_id in source_ids if source_id in case_by_id]
        technique = _normalize_iso_technique(
            _first_text(coverage_item, "method", "suggested_test_method", "test_method", "technique", "coverage_criterion")
        )
        requirement_id = _first_text(coverage_item, "requirement", "requirement_id", "req_id")
        coverage_label = _first_text(coverage_item, "coverage_label")
        coverage_text = _first_text(coverage_item, "coverage_item", "test_point", "description", "name")
        detail_id = f"DTC-{index:03d}"
        expected_results = _unique(_first_text(case, "expected_result", "expected") for case in source_cases)
        if not expected_results:
            expected_results = [f"The system satisfies {coverage_label or coverage_id}: {coverage_text}."]
        priority = _highest_priority(
            [
                _first_text(coverage_item, "priority", "test_priority"),
                *[_first_text(case, "priority", "test_priority") for case in source_cases],
            ]
        )
        source_inputs = _unique(_first_text(case, "input") for case in source_cases)
        detailed_cases.append(
            {
                "test_case_id": detail_id,
                "title": f"Atomic Coverage Isolation detailed test for {coverage_label or coverage_id}",
                "source_black_box_case_ids": source_ids,
                "covered_coverage_items": [coverage_id],
                "preconditions": [
                    "Target application is deployed",
                    "Test fixture is isolated for this atomic coverage item",
                ],
                "steps": [
                    f"Prepare data and state for {coverage_text or coverage_id}.",
                    "Execute the mapped source black-box scenario.",
                    "Assert the response, validation result, and relevant persisted state.",
                ],
                "test_data": {
                    "source_inputs": source_inputs,
                    "coverage_label": coverage_label,
                    "coverage_item": coverage_text,
                },
                "expected_result": " | ".join(expected_results),
                "isolation_strategy": "Atomic Coverage Isolation: one detailed test case is isolated for exactly one atomic coverage item.",
                "priority": priority,
                # Legacy aliases retained for detailed-test and oracle helper compatibility.
                "id": detail_id,
                "requirement_id": requirement_id,
                "coverage_item_id": coverage_id,
                "test_method": technique,
                "test_priority": priority,
                "execution_status": "Not Run",
            }
        )
    return detailed_cases


def analyze_test_results(
    coverage_items: list[dict[str, Any]],
    detailed_test_cases: list[dict[str, Any]] | None = None,
    black_box_test_cases: list[dict[str, Any]] | None = None,
    coverage_mappings: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Analyze coverage after detailed test case generation."""
    coverage = _normalize_rows(coverage_items)
    detailed = _normalize_rows(detailed_test_cases or [])
    black_box = _normalize_rows(black_box_test_cases or [])
    mappings = _normalize_rows(coverage_mappings or [])
    detailed_by_coverage: dict[str, list[str]] = {}
    for row in detailed:
        detail_id = _first_text(row, "test_case_id", "id", "test_id")
        for coverage_id in _as_list(row.get("covered_coverage_items") or row.get("coverage_item_id")):
            detailed_by_coverage.setdefault(coverage_id, []).append(detail_id)

    mapping_by_coverage: dict[str, dict[str, Any]] = {}
    for mapping in mappings:
        coverage_id = _first_text(mapping, "coverage_id", "id", "coverage_item_id")
        if coverage_id:
            mapping_by_coverage[coverage_id] = mapping

    mapping_matrix: list[dict[str, Any]] = []
    traceability_rows: list[dict[str, Any]] = []
    technique_counts: dict[str, dict[str, Any]] = {}
    uncovered: list[dict[str, Any]] = []
    covered_total = 0
    for index, item in enumerate(coverage, start=1):
        coverage_id = _first_text(item, "coverage_id", "id", "coverage_item_id", "item_id") or f"CI-{index:03d}"
        technique = _normalize_iso_technique(_first_text(item, "method", "suggested_test_method", "test_method", "technique"))
        mapping = mapping_by_coverage.get(coverage_id, {})
        mapped_test_ids = _unique(
            [
                *_as_list(mapping.get("test_case_ids")),
                *_as_list(item.get("source_test_case_ids") or item.get("linked_test_cases")),
            ]
        )
        detailed_ids = _unique(detailed_by_coverage.get(coverage_id, []))
        status = "Covered" if mapped_test_ids or detailed_ids else "Uncovered"
        if status == "Covered":
            covered_total += 1
        else:
            uncovered.append(item)
        summary = technique_counts.setdefault(technique, {"technique": technique, "total_items": 0, "covered_items": 0, "uncovered_items": 0, "coverage_rate": 0.0})
        summary["total_items"] += 1
        if status == "Covered":
            summary["covered_items"] += 1
        else:
            summary["uncovered_items"] += 1
        row = {
            "coverage_id": coverage_id,
            "coverage_label": _first_text(item, "coverage_label") or _first_text(mapping, "coverage_label"),
            "technique": technique,
            "requirement_id": _first_text(item, "requirement", "requirement_id", "req_id"),
            "test_case_ids": mapped_test_ids,
            "detailed_test_case_ids": detailed_ids,
            "coverage_status": status,
        }
        mapping_matrix.append(row)
        traceability_rows.append(
            {
                "requirement_id": row["requirement_id"],
                "coverage_item_id": coverage_id,
                "coverage_label": row["coverage_label"],
                "test_method": technique,
                "test_case_ids": " | ".join(mapped_test_ids) or "None",
                "detailed_test_case_ids": " | ".join(detailed_ids) or "None",
                "coverage_status": status,
                "test_point": _first_text(item, "coverage_item", "test_point", "description", "name"),
            }
        )

    total_items = len(coverage)
    for summary in technique_counts.values():
        summary["coverage_rate"] = round((summary["covered_items"] / summary["total_items"]) * 100, 2) if summary["total_items"] else 0.0
    coverage_rate = round((covered_total / total_items) * 100, 2) if total_items else 0.0
    return {
        "coverage_summary": {
            "total_coverage_items": total_items,
            "covered_coverage_items": covered_total,
            "uncovered_coverage_items": total_items - covered_total,
            "coverage_rate": coverage_rate,
            "black_box_test_cases": len(black_box),
            "detailed_test_cases": len(detailed),
        },
        "technique_summary": sorted(technique_counts.values(), key=lambda row: row["technique"]),
        "coverage_gaps": [
            {
                "coverage_id": _first_text(item, "coverage_id", "id", "coverage_item_id", "item_id"),
                "coverage_label": _first_text(item, "coverage_label"),
                "coverage_item": _first_text(item, "coverage_item", "test_point", "description", "name"),
                "method": _normalize_iso_technique(_first_text(item, "method", "suggested_test_method", "test_method", "technique")),
                "requirement": _first_text(item, "requirement", "requirement_id", "req_id"),
            }
            for item in uncovered
        ],
        "uncovered_coverage_items": uncovered,
        "mapping_matrix": mapping_matrix,
        "traceability_rows": traceability_rows,
        "result_summary": (
            f"{covered_total}/{total_items} coverage items are covered across "
            f"{len(detailed)} detailed test cases using EP/BV/DT black-box techniques."
        ),
    }


def generate_oracle_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Generate deterministic oracle rows from visible test cases."""
    oracles: list[dict[str, Any]] = []
    for index, row in enumerate(_normalize_rows(rows), start=1):
        test_case_id = _first_text(row, "id", "test_id", "test_case_id") or f"TC-{index:03d}"
        expected_result = _first_text(row, "expected_result", "expected")
        if not expected_result:
            expected_result = _expected_result_from_method(_first_text(row, "test_method", "technique"))
        oracles.append(
            {
                "id": f"ORACLE-{index:03d}",
                "test_case_id": test_case_id,
                "requirement_id": _first_text(row, "requirement_id", "req_id"),
                "coverage_item_id": _first_text(row, "coverage_item_id", "coverage_item_ids", "related_coverage_items"),
                "test_data": _as_list(row.get("test_data")),
                "expected_result": expected_result,
                "oracle_basis": "Derived from reviewed requirement text, selected test method, concrete test data, and expected Q&A state.",
                "confidence": "Medium",
                "review_required": True,
            }
        )
    return oracles


def generate_state_models_local(
    structured_requirements: list[dict[str, Any]],
    coverage_items: list[dict[str, Any]] | None = None,
    coverage_criterion: str = "All-State Coverage",
) -> list[dict[str, Any]]:
    """Generate a small deterministic state model for the white-box branch."""
    requirements = _normalize_rows(structured_requirements)
    coverage = _normalize_rows(coverage_items or [])
    models: list[dict[str, Any]] = []
    for index, requirement in enumerate(requirements[:3], start=1):
        requirement_id = _first_text(requirement, "id", "requirement_id") or f"REQ-{index:03d}"
        targets = [
            _first_text(item, "id", "coverage_item_id", "item_id")
            for item in coverage
            if _first_text(item, "requirement_id", "req_id") == requirement_id
        ]
        if not targets:
            targets = [f"CI-{requirement_id}-STATE"]
        model_id = f"SM-{requirement_id}"
        transition_id = f"TR-{requirement_id}-01"
        sequence_id = f"SEQ-{requirement_id}-01"
        test_case_id = f"TC-WB-{requirement_id}-01"
        models.append(
            {
                "id": model_id,
                "requirement_id": requirement_id,
                "coverage_targets": targets,
                "model_kind": "state_transition_model",
                "model_scope": f"Bootcamp Q&A state behavior for {requirement_id}",
                "modeling_layer": "Django view/model state",
                "model_boundary": "Starts before the Q&A action is submitted and ends after the response and database state are observable.",
                "states": ["Initial", "Authorized", "Rejected", "State Updated"],
                "state_definitions": [
                    {"id": "S0", "name": "Initial", "description": "No action has been applied yet.", "state_type": "initial"},
                    {"id": "S1", "name": "Authorized", "description": "The request passed authentication and authorization checks.", "state_type": "normal"},
                    {"id": "S2", "name": "Rejected", "description": "The request is rejected because a guard condition is not satisfied.", "state_type": "final"},
                    {"id": "S3", "name": "State Updated", "description": "The valid Q&A action updates the expected application state.", "state_type": "final"},
                ],
                "initial_state": "Initial",
                "final_states": ["Rejected", "State Updated"],
                "state_descriptions": {
                    "Initial": "Before the Q&A action.",
                    "Authorized": "Authentication and ownership guards passed.",
                    "Rejected": "Invalid or unauthorized path.",
                    "State Updated": "Valid path with observable Q&A state update.",
                },
                "assumptions": ["Test database is isolated", "Target Q&A records exist"],
                "model_type": "Mealy",
                "derived_from_code": False,
                "source_inputs": {"requirements": [requirement_id], "code_files": ["bootcamp/questions/views.py", "bootcamp/questions/models.py"]},
                "transitions": [
                    {
                        "id": transition_id,
                        "from_state": "Initial",
                        "event": "Submit Q&A action",
                        "condition": "session and domain guard are satisfied",
                        "guard_expression": "authenticated && authorized && valid_input",
                        "to_state": "State Updated",
                        "outcome": "q_and_a_state_updated",
                        "expected_action": "The expected Q&A state change is saved or displayed.",
                        "transition_type": "normal",
                        "priority": "High",
                        "trace_status": "traced",
                        "linked_requirement_ids": [requirement_id],
                        "linked_coverage_target_ids": targets,
                    },
                    {
                        "id": f"TR-{requirement_id}-02",
                        "from_state": "Initial",
                        "event": "Submit invalid or unauthorized Q&A action",
                        "condition": "session, ownership, method, or input guard fails",
                        "guard_expression": "not(authenticated && authorized && valid_input)",
                        "to_state": "Rejected",
                        "outcome": "request_rejected",
                        "expected_action": "The request is rejected and no inconsistent state is saved.",
                        "transition_type": "exception",
                        "priority": "High",
                        "trace_status": "traced",
                        "linked_requirement_ids": [requirement_id],
                        "linked_coverage_target_ids": targets,
                    },
                ],
                "coverage_criterion": coverage_criterion,
                "coverage_goal": {
                    "type": coverage_criterion,
                    "description": "Visit every modeled state and exercise the representative valid and rejected transitions.",
                    "target_states": ["Initial", "Authorized", "Rejected", "State Updated"],
                    "target_transitions": [transition_id, f"TR-{requirement_id}-02"],
                },
                "generated_sequences": [
                    {
                        "id": sequence_id,
                        "covered_states": ["Initial", "State Updated", "Rejected"],
                        "covered_transitions": [transition_id, f"TR-{requirement_id}-02"],
                        "sequence_steps": [
                            "Start from a clean Q&A fixture.",
                            "Execute a valid Q&A action.",
                            "Execute the corresponding invalid or unauthorized action.",
                        ],
                        "expected_result": "The valid path updates the state and the invalid path is rejected without corrupting data.",
                        "test_data": ["valid actor", "invalid actor or input"],
                        "sequence_type": "risk-path",
                        "test_priority": "High",
                        "optimization_rationale": "Covers valid and rejected transitions for a high-risk Q&A behavior.",
                    }
                ],
                "generated_test_cases": [
                    {
                        "id": test_case_id,
                        "source_sequence_id": sequence_id,
                        "requirement_id": requirement_id,
                        "title": f"State model sequence for {requirement_id}",
                        "preconditions": ["Bootcamp Q&A test fixture exists"],
                        "test_steps": ["Run the valid action", "Run the invalid action", "Assert final states"],
                        "test_data": ["valid actor", "invalid actor or input"],
                        "expected_result": "Valid state update is observed; rejected path leaves state unchanged.",
                        "test_priority": "High",
                    }
                ],
                "coverage_report": {
                    "state_coverage": "100%",
                    "transition_coverage": "100%",
                    "covered_states": ["Initial", "Rejected", "State Updated"],
                    "covered_transitions": [transition_id, f"TR-{requirement_id}-02"],
                    "uncovered_states": [],
                    "uncovered_transitions": [],
                    "uncovered_reasons": [],
                },
                "traceability": [
                    {
                        "test_case_id": test_case_id,
                        "sequence_id": sequence_id,
                        "states": ["Initial", "Rejected", "State Updated"],
                        "transitions": [transition_id, f"TR-{requirement_id}-02"],
                        "requirement_ids": [requirement_id],
                        "coverage_item_ids": targets,
                    }
                ],
            }
        )
    return models


def optimize_suite_rows(
    black_box_cases: list[dict[str, Any]] | None = None,
    state_cases: list[dict[str, Any]] | None = None,
    state_sequences: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Prioritize and minimize the visible suite by risk and incremental coverage."""
    candidates: list[dict[str, Any]] = []
    for row in _normalize_rows(black_box_cases or []):
        candidates.append(_suite_row(row, "Black-Box", row.get("test_method") or row.get("technique") or "Requirements-Based Testing"))
    for row in _normalize_rows(state_cases or []):
        candidates.append(_suite_row(row, "State Model", "State Transition Testing"))
    for row in _normalize_rows(state_sequences or []):
        candidates.append(_suite_row(row, "State Sequence", "State Transition Testing", title_key="sequence_steps"))

    priority_rank = {"High": 0, "Medium": 1, "Low": 2}
    seen_coverage: set[str] = set()
    optimized: list[dict[str, Any]] = []
    for row in sorted(candidates, key=lambda item: (priority_rank.get(item["test_priority"], 1), -_safe_int(item.get("risk_score"), 0))):
        coverage_key = row.get("coverage_item_id") or row.get("related_coverage_items") or row.get("id")
        if row["test_priority"] == "High" or coverage_key not in seen_coverage:
            row["retained_reason"] = (
                "High-priority risk coverage"
                if row["test_priority"] == "High"
                else "Adds incremental coverage not already retained"
            )
            optimized.append(row)
            seen_coverage.add(str(coverage_key))
    return optimized


def _selected_document_techniques(selected_techniques: list[str] | None = None) -> list[str]:
    return list(ISO_BLACK_BOX_BASELINE)


def _features_to_be_tested(structured_requirements: list[dict[str, Any]]) -> list[str]:
    features = []
    for index, row in enumerate(structured_requirements, start=1):
        requirement_id = _requirement_id_from_row(row, index)
        text = _requirement_text_from_row(row)
        if text:
            features.append(f"{requirement_id}: {text}")
    return features or ["Bootcamp Q&A module behavior derived from designer-provided requirements."]


def _plan_risks(high_risks: list[dict[str, Any]], risk_ids: list[str]) -> list[str]:
    if not high_risks:
        return ["No high-priority risk is currently identified; the workflow still keeps risk review in scope to prevent omissions."]
    risks = []
    for row in high_risks[:6]:
        risk_id = _first_text(row, "risk_id") or ", ".join(risk_ids[:3]) or "High-priority risk"
        statement = _first_text(row, "risk_statement", "rationale") or "A high-priority requirement risk may affect test design completeness."
        risks.append(f"{risk_id}: {statement} should be addressed through high-priority black-box cases, coverage mappings, and isolated detailed tests.")
    return risks


def _evidence_level(structured: list[dict[str, Any]], risks: list[dict[str, Any]]) -> str:
    if structured and risks:
        return "Structured requirements and risk analysis are available."
    if structured:
        return "Structured requirements are available; risk analysis may be generated later."
    return "Initial planning is based on designer intent and raw requirement input."


def _document_workflow_rows() -> list[dict[str, Any]]:
    return [
        {
            "stage_order": 1,
            "stage": "Requirement Structuring",
            "purpose": "Turn raw or pasted requirements into stable requirement rows.",
            "entry_inputs": ["designer intent", "raw requirements", "target module"],
            "exit_outputs": ["structured_requirements"],
            "review_gate": "Confirm requirement IDs, descriptions, input fields, conditions, and expected actions.",
        },
        {
            "stage_order": 2,
            "stage": "Risk Analysis",
            "purpose": "Prioritize requirement-derived product risks.",
            "entry_inputs": ["structured_requirements"],
            "exit_outputs": ["risk_analysis"],
            "review_gate": "Confirm risk IDs, likelihood, impact, score, priority, and design response.",
        },
        {
            "stage_order": 3,
            "stage": "Test Plan",
            "purpose": "Define scope, test basis, fixed techniques, workflow gates, deliverables, roles, and risk controls.",
            "entry_inputs": ["structured_requirements", "risk_analysis"],
            "exit_outputs": ["test_plan"],
            "review_gate": "Confirm scope, basis, workflow gates, deliverables, and risk controls.",
        },
        {
            "stage_order": 4,
            "stage": "Overview Design",
            "purpose": "Define the front-loaded test design model before coverage and executable test cases are generated.",
            "entry_inputs": ["structured_requirements", "risk_analysis", "test_plan"],
            "exit_outputs": ["test_design_specification"],
            "review_gate": "Confirm workflow design, requirement-risk trace, technique design, coverage model, detailed-case model, and traceability basis.",
        },
        {
            "stage_order": 5,
            "stage": "Black-Box Test Case Generation",
            "purpose": "Generate EP/BV/DT candidate cases before assigning coverage IDs.",
            "entry_inputs": ["structured_requirements", "risk_analysis", "overview_design"],
            "exit_outputs": ["black_box_test_cases"],
            "review_gate": "Check technique fit, priorities, inputs, and expected results.",
        },
        {
            "stage_order": 6,
            "stage": "Coverage Identification",
            "purpose": "Identify atomic coverage items and map them back to black-box cases.",
            "entry_inputs": ["black_box_test_cases"],
            "exit_outputs": ["coverage_items", "coverage_mappings"],
            "review_gate": "Confirm CI IDs, EP/BV/DT labels, requirement/risk links, and source case mappings.",
        },
        {
            "stage_order": 7,
            "stage": "Detailed Test Case Generation",
            "purpose": "Generate independent detailed tests from atomic coverage items.",
            "entry_inputs": ["coverage_items", "coverage_mappings", "black_box_test_cases"],
            "exit_outputs": ["detailed_test_cases"],
            "review_gate": "Confirm each detailed case has steps, data, oracle, isolation rule, and coverage links.",
        },
        {
            "stage_order": 8,
            "stage": "Traceability Matrix",
            "purpose": "Summarize coverage, gaps, traceability, and remaining risk.",
            "entry_inputs": ["coverage_items", "coverage_mappings", "detailed_test_cases"],
            "exit_outputs": ["coverage_summary", "traceability_rows", "coverage_gaps"],
            "review_gate": "Confirm conclusions are supported by IDs and mappings, not by invented execution results.",
        },
        {
            "stage_order": 9,
            "stage": "Export Test Artifacts",
            "purpose": "Export generated artifacts as reviewable CSV and JSON deliverables.",
            "entry_inputs": ["generated workflow artifacts"],
            "exit_outputs": ["csv_exports", "json_exports"],
            "review_gate": "Confirm only populated artifacts are exported and traceability claims remain evidence-based.",
        },
    ]


def _design_workflow_rows() -> list[dict[str, Any]]:
    return [
        {
            "stage_order": row["stage_order"],
            "stage": row["stage"],
            "input_artifacts": row["entry_inputs"],
            "design_rule": row["purpose"],
            "output_artifacts": row["exit_outputs"],
        }
        for row in _document_workflow_rows()
    ]


def _plan_deliverables() -> list[dict[str, Any]]:
    return [
        {
            "artifact": "Test Plan",
            "produced_by_stage": "Documentation",
            "acceptance_rule": "Scope, strategy, criteria, deliverables, roles, and review checkpoints are explicit.",
        },
        {
            "artifact": "Overview Design",
            "produced_by_stage": "Overview Design",
            "acceptance_rule": "Overview design links requirements, risks, fixed techniques, planned coverage model, detailed-case model, and traceability basis.",
        },
        {
            "artifact": "Structured Requirements and Risk Analysis",
            "produced_by_stage": "Requirement Structuring / Risk Analysis",
            "acceptance_rule": "Requirement IDs and risk IDs are stable and designer-reviewable.",
        },
        {
            "artifact": "Black-Box Cases, Coverage Items, and Coverage Mappings",
            "produced_by_stage": "Black-Box Test Case Generation / Coverage Identification",
            "acceptance_rule": "Black-box rows stay coverage-free; coverage mappings preserve traceability.",
        },
        {
            "artifact": "Detailed Test Case Solutions and Traceability Matrix",
            "produced_by_stage": "Detailed Test Case Generation / Traceability Matrix",
            "acceptance_rule": "Each detailed-test solution preserves full coverage traceability or reports an explicit coverage gap.",
        },
    ]


def _plan_roles() -> list[dict[str, Any]]:
    return [
        {
            "role": "Designer",
            "responsibilities": ["Define module scope", "Review requirement/risk IDs", "Approve selected techniques and detailed-case strategy"],
        },
        {
            "role": "AutoTestDesign",
            "responsibilities": ["Generate evidence tables", "Preserve traceability IDs", "Assemble exportable test documentation"],
        },
        {
            "role": "Reviewer",
            "responsibilities": ["Check dependency order", "Verify coverage mappings", "Confirm result-analysis claims are evidence-based"],
        },
    ]


def _schedule_model(stage_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        {
            "phase": row["stage"],
            "sequence_rule": f"Run after stage {row['stage_order'] - 1}" if row["stage_order"] > 1 else "Run first",
            "dependency": ", ".join(row["entry_inputs"]),
        }
        for row in stage_rows
    ]


def _plan_risk_controls(high_risks: list[dict[str, Any]], risk_ids: list[str]) -> list[dict[str, Any]]:
    if not high_risks:
        return [
            {
                "risk_id": ", ".join(risk_ids[:3]) or "Not yet assigned",
                "concern": "Risk data may be incomplete at initial planning time.",
                "contingency": "Keep risk analysis as a required workflow stage before Test Plan, Overview Design, and black-box generation.",
            }
        ]
    controls = []
    for row in high_risks[:6]:
        risk_id = _first_text(row, "risk_id") or ", ".join(risk_ids[:3]) or "High-priority risk"
        controls.append(
            {
                "risk_id": risk_id,
                "concern": _first_text(row, "risk_statement", "rationale") or "High-priority requirement risk.",
                "contingency": "Prioritize EP/BV/DT black-box cases, coverage mappings, and detailed-test solution review for this risk.",
            }
        )
    return controls


def _review_and_approval_rows() -> list[dict[str, Any]]:
    return [
        {
            "checkpoint": "Plan review",
            "approver": "Test designer",
            "evidence_required": "Scope, strategy, entry/exit criteria, deliverables, and role assignments.",
        },
        {
            "checkpoint": "Design review",
            "approver": "Reviewer or QA lead",
            "evidence_required": "Requirement-risk traceability, technique design, coverage model, and detailed-case model.",
        },
        {
            "checkpoint": "Export review",
            "approver": "Project reviewer",
            "evidence_required": "Integrated test documentation, traceability matrix, and result-analysis summary.",
        },
    ]


def _requirement_ids(structured: list[dict[str, Any]]) -> list[str]:
    return [_requirement_id_from_row(row, index) for index, row in enumerate(structured, start=1)]


def _risk_ids(risks: list[dict[str, Any]]) -> list[str]:
    return [_first_text(row, "risk_id") for row in risks if _first_text(row, "risk_id")]


def _strategy_label(strategy: str) -> str:
    text = str(strategy or "solution1").strip().lower().replace("-", "").replace("_", "")
    if text in {"solution1", "s1", "one"}:
        return "Atomic Coverage Isolation"
    if text in {"solution2", "s2", "optimized", "optimize", "minimal"}:
        return "Optimized Coverage Suite"
    if text in {"solution3", "s3", "isolated", "isolation", "bestisolate"}:
        return "Maximum Isolation Suite"
    if text in {"solution4", "s4", "balanced", "balance"}:
        return "Balanced Coverage Suite"
    return strategy or "Atomic Coverage Isolation"


def _technique_reason(technique: str) -> str:
    normalized = _normalize_iso_technique(technique)
    if normalized == "Boundary Value Analysis":
        return "Suitable for title length, body length, pagination count, session state, and vote/acceptance state boundaries."
    if normalized == "Decision Table Testing":
        return "Suitable for rules combining authentication, owner/non-owner status, POST/AJAX mode, target existence, and input validity."
    return "Suitable for valid/invalid input classes, authentication states, target existence, list types, and text payload classes."


def _markdown_test_plan(plan: dict[str, Any]) -> str:
    context = plan.get("plan_context") if isinstance(plan.get("plan_context"), dict) else {}
    scope = plan.get("scope") if isinstance(plan.get("scope"), dict) else {}
    basis = plan.get("test_basis") if isinstance(plan.get("test_basis"), dict) else {}
    strategy = plan.get("test_strategy") if isinstance(plan.get("test_strategy"), dict) else {}
    workflow_rows = plan.get("workflow_plan") if isinstance(plan.get("workflow_plan"), list) else _document_workflow_rows()
    deliverables = plan.get("deliverables") if isinstance(plan.get("deliverables"), list) else [
        {"artifact": item, "produced_by_stage": "", "acceptance_rule": ""}
        for item in _as_list(plan.get("test_deliverables"))
    ]
    roles = plan.get("roles_and_responsibilities") if isinstance(plan.get("roles_and_responsibilities"), list) else [
        {"role": "Responsibility", "responsibilities": _as_list(plan.get("responsibilities"))}
    ]
    schedule_rows = plan.get("schedule_model") if isinstance(plan.get("schedule_model"), list) else [
        {"phase": "Workflow", "sequence_rule": _first_text(plan, "schedule"), "dependency": ""}
    ]
    risk_controls = plan.get("risk_controls") if isinstance(plan.get("risk_controls"), list) else [
        {"risk_id": "", "concern": item, "contingency": ""}
        for item in _as_list(plan.get("risks_and_contingencies"))
    ]
    approvals = plan.get("review_and_approval") if isinstance(plan.get("review_and_approval"), list) else [
        {"checkpoint": "Approval", "approver": item, "evidence_required": ""}
        for item in _as_list(plan.get("approvals"))
    ]
    return "\n\n".join(
        [
            "## 1. Test Plan",
            f"**Test Plan Identifier**: {_first_text(plan, 'identifier')}",
            "### 1.1 Plan Context\n\n" + _markdown_table(
                ["Field", "Value"],
                [
                    ["Designer intent", context.get("designer_intent", _first_text(plan, "designer_intent"))],
                    ["Source basis", context.get("source_basis", _first_text(plan, "source_basis", "introduction"))],
                    ["Evidence level", context.get("evidence_level", "")],
                ],
            ),
            "### 1.2 Scope\n\n"
            + _markdown_table(
                ["Scope Type", "Content"],
                [
                    ["In scope", scope.get("in_scope") or plan.get("features_to_be_tested") or plan.get("test_items")],
                    ["Out of scope", scope.get("out_of_scope") or plan.get("features_not_to_be_tested")],
                    ["Assumptions", scope.get("assumptions")],
                ],
            ),
            "### 1.3 Test Basis\n\n" + _markdown_table(
                ["Field", "Value"],
                [
                    ["Requirements source", basis.get("requirements_source", "")],
                    ["Risk source", basis.get("risk_source", "")],
                    ["Selected techniques", basis.get("selected_techniques", "")],
                    ["Detailed case strategy", basis.get("detailed_case_strategy", "")],
                ],
            ),
            "### 1.4 Test Strategy\n\n" + _markdown_table(
                ["Strategy Item", "Rule"],
                [
                    ["Approach", strategy.get("approach", _first_text(plan, "approach"))],
                    ["Prioritization", strategy.get("prioritization_rule", "")],
                    ["Technique use", strategy.get("technique_use", "")],
                ],
            ),
            "### 1.5 Workflow Plan\n\n" + _markdown_table(
                ["Order", "Stage", "Purpose", "Entry Inputs", "Exit Outputs", "Review Gate"],
                [
                    [
                        row.get("stage_order", ""),
                        row.get("stage", ""),
                        row.get("purpose", ""),
                        row.get("entry_inputs", ""),
                        row.get("exit_outputs", ""),
                        row.get("review_gate", ""),
                    ]
                    for row in workflow_rows
                    if isinstance(row, dict)
                ],
            ),
            "### 1.6 Entry Criteria\n\n" + _markdown_list(plan.get("entry_criteria")),
            "### 1.7 Exit Criteria\n\n" + _markdown_list(plan.get("exit_criteria") or plan.get("item_pass_fail_criteria")),
            "### 1.8 Suspension and Resumption Criteria\n\n" + _markdown_list(plan.get("suspension_resumption_criteria")),
            "### 1.9 Deliverables\n\n" + _markdown_table(
                ["Artifact", "Produced By", "Acceptance Rule"],
                [
                    [row.get("artifact", ""), row.get("produced_by_stage", ""), row.get("acceptance_rule", "")]
                    for row in deliverables
                    if isinstance(row, dict)
                ],
            ),
            "### 1.10 Environment and Data Needs\n\n" + _markdown_list(plan.get("environment_and_data_needs") or plan.get("environmental_needs")),
            "### 1.11 Roles and Responsibilities\n\n" + _markdown_table(
                ["Role", "Responsibilities"],
                [
                    [row.get("role", ""), row.get("responsibilities", "")]
                    for row in roles
                    if isinstance(row, dict)
                ],
            ),
            "### 1.12 Schedule Model\n\n" + _markdown_table(
                ["Phase", "Sequence Rule", "Dependency"],
                [
                    [row.get("phase", ""), row.get("sequence_rule", ""), row.get("dependency", "")]
                    for row in schedule_rows
                    if isinstance(row, dict)
                ],
            ),
            "### 1.13 Risk Controls\n\n" + _markdown_table(
                ["Risk ID", "Concern", "Contingency"],
                [
                    [row.get("risk_id", ""), row.get("concern", ""), row.get("contingency", "")]
                    for row in risk_controls
                    if isinstance(row, dict)
                ],
            ),
            "### 1.14 Review and Approval\n\n" + _markdown_table(
                ["Checkpoint", "Approver", "Evidence Required"],
                [
                    [row.get("checkpoint", ""), row.get("approver", ""), row.get("evidence_required", "")]
                    for row in approvals
                    if isinstance(row, dict)
                ],
            ),
        ]
    )


def _markdown_test_design(design: dict[str, Any]) -> str:
    context = design.get("design_context") if isinstance(design.get("design_context"), dict) else {}
    scope = design.get("design_scope") if isinstance(design.get("design_scope"), dict) else {}
    inputs = design.get("design_inputs") if isinstance(design.get("design_inputs"), dict) else {}
    workflow_rows = design.get("workflow_design") if isinstance(design.get("workflow_design"), list) else []
    coverage_model = design.get("coverage_model") if isinstance(design.get("coverage_model"), dict) else {}
    detailed_model = design.get("detailed_case_model") if isinstance(design.get("detailed_case_model"), dict) else {}
    result_model = design.get("result_analysis_model") if isinstance(design.get("result_analysis_model"), dict) else {}
    technique_rows = [
        [
            item.get("technique", ""),
            item.get("suitability", item.get("reason", "")),
            item.get("coverage_dimension", ""),
            item.get("output_label_prefix", ""),
        ]
        for item in (design.get("technique_design") or design.get("selected_techniques") or [])
        if isinstance(item, dict)
    ]
    trace_rows = [
        [item.get("requirement_id", ""), item.get("risk_id", ""), item.get("priority", ""), item.get("feature", ""), item.get("design_response", "")]
        for item in (design.get("requirement_risk_trace") or design.get("requirements_trace") or [])
        if isinstance(item, dict)
    ]
    if not coverage_model:
        coverage_model = design.get("coverage_strategy") if isinstance(design.get("coverage_strategy"), dict) else {}
    if not detailed_model:
        detailed_model = design.get("detailed_case_strategy") if isinstance(design.get("detailed_case_strategy"), dict) else {}
    if not workflow_rows:
        workflow_rows = [
            {"stage_order": index, "stage": "Design Rule", "input_artifacts": "", "design_rule": item, "output_artifacts": ""}
            for index, item in enumerate(_as_list(design.get("design_approach")), start=1)
        ]
    return "\n\n".join(
        [
            "## 2. Overview Design",
            f"**Overview Design Identifier**: {_first_text(design, 'identifier')}",
            "### 2.1 Design Context\n\n" + _markdown_table(
                ["Field", "Value"],
                [
                    ["Objective", context.get("objective", _first_text(design, "design_objective"))],
                    ["Designer intent", context.get("designer_intent", _first_text(design, "designer_intent"))],
                    ["Workflow rule", context.get("workflow_rule", "")],
                ],
            ),
            "### 2.2 Design Scope\n\n" + _markdown_table(
                ["Field", "Value"],
                [
                    ["Features covered", scope.get("features_covered") or design.get("features_covered")],
                    ["Requirement IDs", scope.get("requirement_ids", "")],
                    ["Risk IDs", scope.get("risk_ids", "")],
                ],
            ),
            "### 2.3 Design Inputs\n\n" + _markdown_table(
                ["Input", "Count or Value"],
                [
                    ["Structured requirements", inputs.get("structured_requirement_count", 0)],
                    ["Risk rows", inputs.get("risk_count", 0)],
                    ["Coverage items", inputs.get("coverage_item_count", coverage_model.get("coverage_item_count", 0))],
                    ["Coverage mappings", inputs.get("coverage_mapping_count", coverage_model.get("coverage_mapping_count", 0))],
                    ["Detailed test cases", inputs.get("detailed_test_case_count", detailed_model.get("detailed_test_case_count", 0))],
                    ["Selected techniques", inputs.get("selected_techniques", "")],
                ],
            ),
            "### 2.4 Workflow Design\n\n" + _markdown_table(
                ["Order", "Stage", "Input Artifacts", "Design Rule", "Output Artifacts"],
                [
                    [
                        row.get("stage_order", ""),
                        row.get("stage", ""),
                        row.get("input_artifacts", ""),
                        row.get("design_rule", ""),
                        row.get("output_artifacts", ""),
                    ]
                    for row in workflow_rows
                    if isinstance(row, dict)
                ],
            ),
            "### 2.5 Requirement, Risk, and Design Response Trace\n\n" + _markdown_table(["Requirement ID", "Risk ID", "Priority", "Feature", "Design Response"], trace_rows),
            "### 2.6 Technique Design\n\n" + _markdown_table(["Technique", "Suitability", "Coverage Dimension", "Label Prefix"], technique_rows),
            "### 2.7 Coverage Model\n\n"
            + _markdown_table(
                ["Item", "Content"],
                [
                    ["ID policy", coverage_model.get("id_policy", "")],
                    ["Mapping policy", coverage_model.get("mapping_policy", coverage_model.get("rule", ""))],
                    ["Coverage item count", coverage_model.get("coverage_item_count", 0)],
                    ["Mapping count", coverage_model.get("coverage_mapping_count", 0)],
                    ["Required fields", coverage_model.get("required_fields", "")],
                ],
            ),
            "### 2.8 Detailed Test Case Model\n\n"
            + _markdown_table(
                ["Item", "Content"],
                [
                    ["Mode", detailed_model.get("mode", "solution1")],
                    ["Name", detailed_model.get("name", _strategy_label("solution1"))],
                    ["Detailed test case count", detailed_model.get("detailed_test_case_count", 0)],
                    ["Generation rule", detailed_model.get("generation_rule", detailed_model.get("rule", ""))],
                    ["Required fields", detailed_model.get("required_fields", "")],
                ],
            ),
            "### 2.9 Pass/Fail and Oracle Model\n\n" + _markdown_list(design.get("pass_fail_oracle_model") or design.get("pass_fail_design")),
            "### 2.10 Review Controls\n\n" + _markdown_list(design.get("review_controls")),
            "### 2.11 Result Analysis Model\n\n" + _markdown_table(
                ["Field", "Value"],
                [
                    ["Basis", result_model.get("basis", _first_text(design, "test_summary_basis"))],
                    ["Input artifacts", result_model.get("input_artifacts", "")],
                    ["Must not invent", result_model.get("must_not_invent", "")],
                ],
            ),
            "### 2.12 Assumptions and Constraints\n\n" + _markdown_list(design.get("assumptions_and_constraints") or design.get("assumptions")),
        ]
    )


def _markdown_detailed_test_solutions(
    detailed_test_cases: list[dict[str, Any]],
    all_detailed_solutions: dict[str, Any],
    solution_summary: list[dict[str, Any]],
) -> str:
    summary_rows = [
        [
            _first_text(row, "name") or _strategy_label(_first_text(row, "mode")),
            _first_text(row, "test_case_count"),
            _first_text(row, "coverage_item_count"),
            f"{_first_text(row, 'coverage_rate')}%",
            _first_text(row, "average_coverage_density"),
            _first_text(row, "isolation_level"),
        ]
        for row in solution_summary
    ]
    sections = ["## 7. Detailed Test Case Solutions"]
    if summary_rows:
        sections.append(
            "### 7.1 Solution Summary\n\n"
            + _markdown_table(
                ["Solution", "Detailed Cases", "Coverage Items", "Coverage Rate", "Average Density", "Isolation"],
                summary_rows,
            )
        )

    if all_detailed_solutions:
        mode_order = ["solution1", "solution2", "solution3", "solution4"]
        for display_index, mode in enumerate(mode_order, start=2 if summary_rows else 1):
            payload = all_detailed_solutions.get(mode)
            if not isinstance(payload, dict):
                continue
            rows = _normalize_rows(payload.get("test_cases") or payload.get("detailed_test_cases") or [])
            sections.append(
                f"### 7.{display_index} {_strategy_label(mode)}\n\n"
                + _markdown_detailed_case_table(rows)
            )
    else:
        sections.append("### 7.1 Selected Detailed Test Cases\n\n" + _markdown_detailed_case_table(detailed_test_cases))
    return "\n\n".join(sections)


def _markdown_detailed_case_table(rows: list[dict[str, Any]]) -> str:
    return _markdown_table(
        ["Detailed Case ID", "Title", "Source Black-Box Cases", "Coverage Items", "Preconditions", "Steps", "Test Data", "Expected Result", "Isolation Strategy", "Priority"],
        [
            [
                _first_text(row, "test_case_id", "id"),
                _first_text(row, "title"),
                ", ".join(_as_list(row.get("source_black_box_case_ids"))),
                ", ".join(_as_list(row.get("covered_coverage_items") or row.get("coverage_item_id"))),
                "; ".join(_as_list(row.get("preconditions"))),
                "; ".join(_as_list(row.get("steps") or row.get("test_steps"))),
                _first_text(row, "test_data"),
                _first_text(row, "expected_result"),
                _first_text(row, "isolation_strategy"),
                _first_text(row, "priority", "test_priority"),
            ]
            for row in rows
        ],
    )


def _markdown_result_analysis(result_analysis: dict[str, Any]) -> str:
    summary = result_analysis.get("coverage_summary") if isinstance(result_analysis.get("coverage_summary"), dict) else {}
    techniques = result_analysis.get("technique_summary") if isinstance(result_analysis.get("technique_summary"), list) else []
    return "\n\n".join(
        [
            "## 8. Traceability Matrix / Test Summary",
            _markdown_table(
                ["Metric", "Value", "Notes"],
                [
                    ["Total coverage items", summary.get("total_coverage_items", 0), "From Coverage Identification."],
                    ["Covered coverage items", summary.get("covered_coverage_items", 0), "Supported by coverage_mappings and detailed_test_cases."],
                    ["Uncovered coverage items", summary.get("uncovered_coverage_items", 0), "Gaps identified during Result Analysis."],
                    ["Coverage rate", f"{summary.get('coverage_rate', 0)}%", "Covered coverage items / total coverage items."],
                    ["Black-box test cases", summary.get("black_box_test_cases", 0), "Generated before Coverage Identification; no coverage_item_id on black-box rows."],
                    ["Detailed test cases", summary.get("detailed_test_cases", 0), "Selected detailed solution cases."],
                ],
            ),
            "### 8.1 Technique Coverage Statistics\n\n"
            + _markdown_table(
                ["Technique", "Coverage Items", "Covered", "Uncovered", "Coverage Rate"],
                [
                    [
                        item.get("technique", ""),
                        item.get("total_items", 0),
                        item.get("covered_items", 0),
                        item.get("uncovered_items", 0),
                        f"{item.get('coverage_rate', 0)}%",
                    ]
                    for item in techniques
                    if isinstance(item, dict)
                ],
            ),
            f"### 8.2 Test Summary\n\n{result_analysis.get('result_summary', 'Result analysis is generated from coverage items, coverage mappings, and detailed test cases.')}",
        ]
    )


def _markdown_list(values: Any) -> str:
    items = _as_list(values)
    if not items:
        return "- None"
    return "\n".join(f"- {item}" for item in items)


def _markdown_table(headers: list[Any], rows: list[list[Any]]) -> str:
    header_line = "| " + " | ".join(_escape_markdown_cell(header) for header in headers) + " |"
    divider = "| " + " | ".join("---" for _ in headers) + " |"
    if not rows:
        body = "| " + " | ".join("None" for _ in headers) + " |"
        return "\n".join([header_line, divider, body])
    body_lines = []
    for row in rows:
        padded = [*row, *([""] * max(0, len(headers) - len(row)))]
        body_lines.append("| " + " | ".join(_escape_markdown_cell(value) for value in padded[:len(headers)]) + " |")
    return "\n".join([header_line, divider, *body_lines])


def _escape_markdown_cell(value: Any) -> str:
    if isinstance(value, (list, tuple, set)):
        value = ", ".join(str(item) for item in value)
    if isinstance(value, dict):
        value = "; ".join(f"{key}: {item}" for key, item in value.items())
    return str(value if value is not None else "").replace("\n", " ").replace("|", "\\|").strip()


def _slug_id(value: str) -> str:
    cleaned = "".join(ch if ch.isalnum() else "-" for ch in str(value or "module")).strip("-")
    return "-".join(part for part in cleaned.upper().split("-") if part) or "MODULE"


def _risk_rows_by_requirement(rows: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    return {
        _first_text(row, "requirement", "requirement_id", "req_id"): row
        for row in _normalize_rows(rows)
        if _first_text(row, "requirement", "requirement_id", "req_id")
    }


def _requirement_id_from_row(row: dict[str, Any], index: int) -> str:
    requirement = row.get("requirement")
    if isinstance(requirement, dict):
        nested = str(requirement.get("requirement_id") or requirement.get("id") or "").strip()
        if nested:
            return nested
    return _first_text(row, "requirement_id", "id", "req_id") or f"REQ-{index:03d}"


def _requirement_text_from_row(row: dict[str, Any]) -> str:
    requirement = row.get("requirement")
    if isinstance(requirement, dict):
        return str(requirement.get("raw_text") or requirement.get("title") or requirement.get("description") or "").strip()
    return _first_text(row, "requirement", "requirement_description", "raw_text", "description", "title")


def _normalize_iso_technique(value: Any) -> str:
    text = str(value or "").strip().lower()
    if "boundary" in text or "边界" in text or text in {"bv", "bva"}:
        return "Boundary Value Analysis"
    if "decision" in text or "决策" in text or text in {"dt", "decision table"}:
        return "Decision Table Testing"
    if "equivalence" in text or "等价" in text or text in {"ep", "equivalence partition"}:
        return "Equivalence Partitioning"
    return "Equivalence Partitioning"


def _coverage_label_prefix(technique: str) -> str:
    normalized = _normalize_iso_technique(technique)
    if normalized == "Boundary Value Analysis":
        return "BV"
    if normalized == "Decision Table Testing":
        return "DT"
    return "EP"


def _coverage_dimension_for_technique(technique: str) -> str:
    normalized = _normalize_iso_technique(technique)
    if normalized == "Boundary Value Analysis":
        return "Boundary Value"
    if normalized == "Decision Table Testing":
        return "Decision Rule"
    return "Equivalence Class"


def _target_level_for_technique(technique: str) -> str:
    normalized = _normalize_iso_technique(technique)
    if normalized == "Boundary Value Analysis":
        return "Representative below, at, and above boundary behavior is mapped to executable detailed tests."
    if normalized == "Decision Table Testing":
        return "Representative condition/action rules are mapped to executable detailed tests."
    return "Representative valid and invalid equivalence classes are mapped to executable detailed tests."


def _case_details_for_requirement_method(method: str, row: dict[str, Any], requirement_text: str) -> tuple[str, list[str], str]:
    text = requirement_text or "the requirement behavior"
    input_fields = _as_list(row.get("input_fields")) or ["primary input or user context"]
    data_ranges = _as_list(row.get("data_ranges")) or ["valid and invalid values"]
    conditions = _as_list(row.get("conditions")) or ["business preconditions satisfied", "business preconditions not satisfied"]
    expected_actions = _as_list(row.get("expected_action") or row.get("expected_actions")) or ["system performs the stated observable behavior"]
    if method == "Boundary Value Analysis":
        return (
            f"Boundary value behavior for {text[:70]}",
            [f"field: {input_fields[0]}", f"range: {data_ranges[0]}", "values: below minimum | at boundary | above maximum"],
            f"Boundary values are accepted or rejected according to the requirement; expected action: {expected_actions[0]}.",
        )
    if method == "Decision Table Testing":
        return (
            f"Decision rule behavior for {text[:70]}",
            [f"conditions: {' | '.join(conditions[:3])}", f"expected action: {expected_actions[0]}"],
            "The observed result follows the selected condition/action rule, and invalid combinations are rejected safely.",
        )
    return (
        f"Equivalence partition behavior for {text[:70]}",
        [f"valid partition: {input_fields[0]} satisfies requirement", f"invalid partition: {input_fields[0]} violates requirement"],
        f"Valid partitions complete the expected behavior; invalid partitions are rejected without inconsistent state changes.",
    )


def _case_steps_for_method(method: str, requirement_text: str) -> list[str]:
    if method == "Boundary Value Analysis":
        return [
            "Prepare test data at the selected boundary relation.",
            "Execute the requirement behavior with the boundary data.",
            "Compare the response, validation message, and stored state with the expected result.",
        ]
    if method == "Decision Table Testing":
        return [
            "Prepare the condition combination represented by the decision rule.",
            "Execute the requirement behavior once for that rule.",
            "Verify the observed action and any rejection or state update.",
        ]
    return [
        "Prepare a representative valid or invalid equivalence class.",
        "Execute the requirement behavior with that class.",
        "Verify the observable result and any state side effects.",
    ]


def _case_preconditions_for_requirement(row: dict[str, Any]) -> list[str]:
    explicit = _as_list(row.get("preconditions"))
    if explicit:
        return explicit
    return [
        "Target application is deployed",
        "Test data and user context are isolated for this scenario",
    ]


def _coverage_item_text_from_case(case: dict[str, Any], requirement_row: dict[str, Any]) -> str:
    case_title = _first_text(case, "case_name", "title", "name")
    requirement_text = _requirement_text_from_row(requirement_row) if requirement_row else ""
    technique = _normalize_iso_technique(_first_text(case, "technique", "test_method", "method"))
    if case_title:
        return case_title
    if requirement_text:
        return f"{_coverage_dimension_for_technique(technique)} coverage for {requirement_text[:90]}"
    return f"{_coverage_dimension_for_technique(technique)} coverage identified from black-box case"


def _chunks(items: list[dict[str, Any]], size: int) -> list[list[dict[str, Any]]]:
    size = max(1, size)
    return [items[index:index + size] for index in range(0, len(items), size)]


def _unique(values: Iterable[Any]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for value in values:
        text = str(value or "").strip()
        if text and text not in seen:
            seen.add(text)
            result.append(text)
    return result


def _highest_priority(values: Iterable[Any]) -> str:
    rank = {"High": 0, "Medium": 1, "Low": 2}
    normalized = [
        _normalize_priority_text(value)
        for value in values
        if str(value or "").strip()
    ]
    if not normalized:
        return "Medium"
    return sorted(normalized, key=lambda value: rank.get(value, 1))[0]


def _normalize_priority_text(value: Any) -> str:
    text = str(value or "").strip().lower()
    if text in {"high", "h", "高"}:
        return "High"
    if text in {"low", "l", "低"}:
        return "Low"
    return "Medium"


def _detailed_steps_from_source_cases(cases: list[dict[str, Any]]) -> list[str]:
    steps: list[str] = []
    for case in cases:
        source_id = _first_text(case, "case_id", "id", "test_id", "test_case_id")
        title = _first_text(case, "case_name", "title", "name")
        source_steps = _as_list(case.get("steps") or case.get("test_steps"))
        if source_steps:
            steps.extend(f"{source_id}: {step}" for step in source_steps)
        else:
            steps.append(f"{source_id}: Execute {title or 'the source black-box scenario'}")
    return steps or ["Execute the grouped black-box scenarios and verify every expected result."]


def _detailed_title(requirement_id: str, technique: str, coverage_labels: list[str], cases: list[dict[str, Any]]) -> str:
    labels = ", ".join(coverage_labels[:3])
    if labels:
        return f"{technique} detailed test for {requirement_id} ({labels})"
    first_title = _first_text(cases[0], "case_name", "title", "name") if cases else ""
    return f"{technique} detailed test for {requirement_id}: {first_title[:70]}"


def _case_template_for_method(method: str, item: dict[str, Any]) -> tuple[str, list[str], str]:
    coverage_text = _first_text(item, "coverage_point", "coverage_item", "test_point", "description", "name") or "coverage item"
    if method == "Boundary Value Analysis":
        return (
            f"Boundary check for {coverage_text[:70]}",
            ["boundary_relation: below/at/above", f"coverage_item: {_first_text(item, 'id', 'coverage_item_id')}"],
            "Boundary values are accepted or rejected according to the allowed range, and invalid values do not change Q&A state.",
        )
    if method == "Decision Table Testing":
        return (
            f"Decision-table rule for {coverage_text[:70]}",
            ["condition_state: satisfied/not_satisfied", "action: Q&A operation"],
            "The observed action matches the decision-table rule and unauthorized or invalid combinations are rejected.",
        )
    if method == "State Transition Testing":
        return (
            f"State transition for {coverage_text[:70]}",
            ["initial_state: before action", "event: Q&A operation", "target_state: after action"],
            "The state transition reaches the expected target state and no illegal transition is accepted.",
        )
    return (
        f"Equivalence class for {coverage_text[:70]}",
        ["partition_class: valid", "partition_class: invalid"],
        "Valid partitions complete the expected behavior; invalid partitions are rejected without inconsistent state changes.",
    )


def _expected_result_from_method(method: str) -> str:
    if method == "Boundary Value Analysis":
        return "Boundary data is handled exactly according to the allowed range and validation rule."
    if method == "Decision Table Testing":
        return "The observed result follows the selected decision-table rule."
    if method == "State Transition Testing":
        return "The target state after the transition matches the state model expectation."
    return "The valid equivalence class is accepted and the invalid equivalence class is rejected."


def build_traceability_rows(
    coverage_items: list[dict[str, Any]] | None = None,
    black_box_cases: list[dict[str, Any]] | None = None,
    state_sequences: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    coverage = _normalize_rows(coverage_items or [])
    sequences = _normalize_rows(state_sequences or [])
    traceability: list[dict[str, Any]] = []
    for index, item in enumerate(coverage, start=1):
        coverage_id = _first_text(item, "coverage_id", "id", "coverage_item_id", "item_id") or f"CI-{index:03d}"
        linked: list[str] = []
        linked.extend(_as_list(item.get("source_test_case_ids") or item.get("linked_test_cases")))
        linked.extend(
            _first_text(sequence, "id", "sequence_id")
            for sequence in sequences
            if coverage_id in _as_list(sequence.get("related_coverage_items") or sequence.get("coverage_item_ids"))
        )
        linked = _unique(linked)
        traceability.append(
            {
                "requirement_id": _first_text(item, "requirement", "requirement_id", "req_id"),
                "coverage_item_id": coverage_id,
                "coverage_label": _first_text(item, "coverage_label"),
                "risk_id": _first_text(item, "risk", "risk_id"),
                "test_method": _first_text(item, "suggested_test_method", "test_method", "technique") or "Not Selected",
                "test_case_ids": " | ".join(test_id for test_id in linked if test_id) or "None",
                "coverage_status": "Covered" if linked else "Uncovered",
                "test_point": _first_text(item, "coverage_item", "test_point", "description", "name"),
            }
        )
    return traceability


def build_evidence_package(payload: dict[str, Any]) -> dict[str, Any]:
    """Build a standard FR-aligned export package without mutating UI data."""
    structured = _normalize_rows(payload.get("structured_requirements", []))
    risk_register = _normalize_rows(payload.get("risk_register") or payload.get("risk_analysis") or payload.get("requirement_risk_scores") or [])
    coverage = _normalize_rows(payload.get("coverage_items", []))
    coverage_mappings = _normalize_rows(payload.get("coverage_mappings", []))
    black_box = _normalize_rows(payload.get("black_box_test_cases", []))
    detailed = _normalize_rows(payload.get("detailed_test_cases", []))
    all_detailed_solutions = payload.get("all_detailed_solutions") or payload.get("all_solutions")
    if not isinstance(all_detailed_solutions, dict):
        all_detailed_solutions = {}
    solution_summary = _normalize_rows(payload.get("solution_summary", []))
    state_models = _normalize_rows(payload.get("state_models", []))
    state_cases = _normalize_rows(payload.get("state_generated_test_cases", []))
    state_sequences = _normalize_rows(payload.get("state_test_sequences", []))
    test_oracles = _normalize_rows(payload.get("test_oracles", []))
    optimized = _normalize_rows(payload.get("optimized_suite", [])) or optimize_suite_rows(black_box, state_cases, state_sequences)
    result_analysis = payload.get("result_analysis") if isinstance(payload.get("result_analysis"), dict) else {}
    if not result_analysis:
        result_analysis = analyze_test_results(
            coverage_items=coverage,
            detailed_test_cases=detailed,
            black_box_test_cases=black_box,
            coverage_mappings=coverage_mappings,
        )
    test_plan = payload.get("test_plan") if isinstance(payload.get("test_plan"), dict) else {}
    test_design_specification = payload.get("test_design_specification") if isinstance(payload.get("test_design_specification"), dict) else {}
    if not test_plan:
        test_plan = generate_test_plan(
            structured,
            risk_register,
            target_module=str(payload.get("target_module") or "Bootcamp Q&A"),
            designer_intent=str(payload.get("designer_intent") or ""),
            raw_requirements=str(payload.get("raw_requirements") or payload.get("content") or ""),
            selected_techniques=payload.get("selected_techniques") if isinstance(payload.get("selected_techniques"), list) else None,
            detailed_case_strategy=str(payload.get("detailed_case_strategy") or "solution1"),
            language=str(payload.get("language") or DEFAULT_DOCUMENT_LANGUAGE),
        )
    if not test_design_specification:
        test_design_specification = generate_test_design_specification(
            structured,
            risk_register,
            coverage,
            coverage_mappings,
            detailed,
            target_module=str(payload.get("target_module") or "Bootcamp Q&A"),
            designer_intent=str(payload.get("designer_intent") or ""),
            selected_techniques=payload.get("selected_techniques") if isinstance(payload.get("selected_techniques"), list) else None,
            detailed_case_strategy=str(payload.get("detailed_case_strategy") or "solution1"),
            language=str(payload.get("language") or DEFAULT_DOCUMENT_LANGUAGE),
        )
    integrated_ieee829_document = payload.get("integrated_ieee829_document") if isinstance(payload.get("integrated_ieee829_document"), dict) else {}
    if not integrated_ieee829_document:
        integrated_ieee829_document = assemble_ieee829_document(
            test_plan=test_plan,
            test_design_specification=test_design_specification,
            structured_requirements=structured,
            risk_analysis=risk_register,
            black_box_test_cases=black_box,
            coverage_items=coverage,
            coverage_mappings=coverage_mappings,
            detailed_test_cases=detailed,
            all_detailed_solutions=all_detailed_solutions,
            solution_summary=solution_summary,
            result_analysis=result_analysis,
            target_module=str(payload.get("target_module") or "Bootcamp Q&A"),
            designer_intent=str(payload.get("designer_intent") or ""),
            raw_requirements=str(payload.get("raw_requirements") or payload.get("content") or ""),
            selected_techniques=payload.get("selected_techniques") if isinstance(payload.get("selected_techniques"), list) else None,
            detailed_case_strategy=str(payload.get("detailed_case_strategy") or "solution1"),
            language=str(payload.get("language") or DEFAULT_DOCUMENT_LANGUAGE),
        )
    traceability = _normalize_rows(payload.get("traceability_rows", [])) or _normalize_rows(result_analysis.get("traceability_rows", [])) or build_traceability_rows(coverage, black_box, state_sequences)
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "workflow": CANONICAL_WORKFLOW_RULE,
        "test_plan": test_plan,
        "test_design_specification": test_design_specification,
        "integrated_ieee829_document": integrated_ieee829_document,
        "structured_requirements": structured,
        "risk_register": risk_register,
        "requirement_risk_scores": payload.get("requirement_risk_scores") or risk_register or score_requirement_rows(structured),
        "coverage_items": coverage,
        "coverage_mappings": coverage_mappings,
        "coverage_risk_scores": payload.get("coverage_risk_scores") or score_coverage_rows(coverage),
        "coverage_strategies": payload.get("coverage_strategies") or select_coverage_strategies(coverage),
        "black_box_test_cases": black_box,
        "selected_detailed_solution": payload.get("selected_solution") or payload.get("selected_detailed_solution") or str(payload.get("detailed_case_strategy") or "solution1"),
        "detailed_test_cases": detailed,
        "all_detailed_solutions": all_detailed_solutions,
        "solution_summary": solution_summary,
        "result_analysis": result_analysis,
        "state_models": state_models,
        "state_generated_test_cases": state_cases,
        "state_test_sequences": state_sequences,
        "test_oracles": test_oracles,
        "traceability_rows": traceability,
        "optimized_suite": optimized,
        "review_log": _normalize_rows(payload.get("review_log", [])),
        "assignment_fr_evidence": {
            "FR1.0_input_parsing": bool(structured or coverage),
            "FR1.1_requirement_structuring": bool(structured),
            "FR2.0_risk_analysis": bool(payload.get("risk_register") or payload.get("requirement_risk_scores") or structured),
            "FR3.0_black_box_design": _has_required_black_box_methods(black_box),
            "FR4.0_coverage_mapping": bool(coverage and coverage_mappings),
            "FR5.0_detailed_test_design": bool(detailed),
            "FR6.0_output_export": True,
            "FR7.0_result_analysis": bool(result_analysis),
            "FR4.0_white_box_modeling": bool(state_models or state_sequences or state_cases),
            "FR5.0_oracle_generation": bool(test_oracles) or all(_first_text(row, "expected_result") for row in black_box),
            "FR7.0_suite_optimization": bool(optimized),
            "legacy_white_box_modeling": bool(state_models or state_sequences or state_cases),
            "legacy_oracle_generation": bool(test_oracles) or all(_first_text(row, "expected_result") for row in black_box),
            "legacy_suite_optimization": bool(optimized),
            "interactive_review": bool(payload.get("review_log")),
        },
    }


def _suite_row(row: dict[str, Any], suite_type: str, method: str, title_key: str = "title") -> dict[str, Any]:
    return {
        "suite_type": suite_type,
        "id": _first_text(row, "id", "test_id", "test_case_id", "sequence_id"),
        "requirement_id": _first_text(row, "requirement_id", "req_id"),
        "coverage_item_id": _first_text(row, "coverage_item_id", "related_coverage_items", "coverage_item_ids"),
        "test_method": method,
        "title": _first_text(row, title_key, "title", "name"),
        "expected_result": _first_text(row, "expected_result", "expected"),
        "test_priority": _first_text(row, "test_priority", "priority") or "Medium",
        "risk_score": _score_from_row(row, default=50),
        "retained_reason": _first_text(row, "retained_reason", "retention_reason") or "",
    }


def _coverage_candidates(row: dict[str, Any], description: str) -> list[dict[str, str]]:
    candidates: list[dict[str, str]] = []
    for field_name in _as_list(row.get("input_fields")):
        candidates.append({"dimension": "Input Field", "text": f"{field_name} input validation is covered for {description}"})
    for data_range in _as_list(row.get("data_ranges")):
        candidates.append({"dimension": "Boundary", "text": f"{data_range} boundary behavior is covered for {description}"})
    for condition in _as_list(row.get("conditions")):
        candidates.append({"dimension": "Condition", "text": condition})
    for action in _as_list(row.get("expected_action") or row.get("expected_actions")):
        candidates.append({"dimension": "Expected Action", "text": action})
    if not candidates:
        candidates.append({"dimension": _risk_category(row), "text": description or "The requirement behavior is observable and testable."})
    return candidates[:6]


def _select_methods_for_text(text: str, dimension: str, score: int) -> list[str]:
    content = f"{text} {dimension}".lower()
    methods = ["Equivalence Partitioning"]
    if _matches(content, "range", "length", "count", "limit", "minimum", "maximum", "empty", "boundary", "0", "1"):
        methods.append("Boundary Value Analysis")
    if _matches(content, "if", "when", "only", "must", "permission", "role", "owner", "ajax", "method", "vote", "accept"):
        methods.append("Decision Table Testing")
    if _matches(content, "state", "transition", "accepted", "unaccepted", "deleted", "visible", "lifecycle"):
        methods.append("State Transition Testing")
    if score >= 75 and "Decision Table Testing" not in methods:
        methods.append("Decision Table Testing")
    for baseline in ISO_BLACK_BOX_BASELINE:
        if baseline not in methods and len(methods) < 3:
            methods.append(baseline)
    return methods


def _preferred_method(methods: list[str], text: str, dimension: str) -> str:
    content = f"{text} {dimension}".lower()
    if "State Transition Testing" in methods and _matches(content, "state", "transition", "accepted", "lifecycle"):
        return "State Transition Testing"
    if "Boundary Value Analysis" in methods and _matches(content, "range", "length", "count", "limit", "minimum", "maximum", "empty", "boundary", "0", "1"):
        return "Boundary Value Analysis"
    if "Decision Table Testing" in methods and _matches(content, "if", "when", "only", "must", "permission", "role", "owner", "ajax", "method", "vote", "accept", "condition"):
        return "Decision Table Testing"
    return methods[0] if methods else "Equivalence Partitioning"


def _has_required_black_box_methods(rows: list[dict[str, Any]]) -> bool:
    methods = {
        _first_text(row, "test_method", "technique", "method")
        for row in rows
        if _first_text(row, "test_method", "technique", "method")
    }
    return set(ISO_BLACK_BOX_BASELINE) <= methods


def _normalize_rows(rows: Any) -> list[dict[str, Any]]:
    if not isinstance(rows, list):
        return []
    return [row for row in rows if isinstance(row, dict)]


def _first_text(row: dict[str, Any], *keys: str) -> str:
    for key in keys:
        value = row.get(key)
        if isinstance(value, list):
            value = " | ".join(str(item).strip() for item in value if str(item).strip())
        if value is not None and str(value).strip():
            return str(value).strip()
    return ""


def _as_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    if isinstance(value, (tuple, set)):
        return [str(item).strip() for item in value if str(item).strip()]
    return [part.strip() for part in str(value).replace(";", "|").split("|") if part.strip()]


def _score_from_row(row: dict[str, Any], default: int) -> int:
    return max(0, min(100, _safe_int(row.get("risk_score") or row.get("score") or row.get("total_score"), default)))


def _safe_int(value: Any, default: int) -> int:
    try:
        return int(float(str(value)))
    except (TypeError, ValueError):
        return default


def _priority_from_score(score: int) -> str:
    if score >= 75:
        return "High"
    if score >= 45:
        return "Medium"
    return "Low"


def _priority_from_matrix_score(score: int) -> str:
    if score >= 15:
        return "High"
    if score >= 8:
        return "Medium"
    return "Low"


def _risk_likelihood(row: dict[str, Any]) -> int:
    explicit = _safe_int(row.get("likelihood") or row.get("l"), 0)
    if explicit:
        return max(1, min(5, explicit))
    text = " ".join(str(value) for value in row.values()).lower()
    value = 3
    if _matches(text, "common", "list", "create", "vote", "answer", "login", "public", "ajax"):
        value += 1
    if _matches(text, "rare", "admin-only", "low frequency"):
        value -= 1
    return max(1, min(5, value))


def _risk_impact(row: dict[str, Any]) -> int:
    explicit = _safe_int(row.get("impact") or row.get("i"), 0)
    if explicit:
        return max(1, min(5, explicit))
    text = " ".join(str(value) for value in row.values()).lower()
    value = 3
    if _matches(text, "auth", "session", "owner", "permission", "security", "xss", "script", "accepted", "vote", "integrity"):
        value += 2
    elif _matches(text, "state", "boundary", "validation", "create", "delete"):
        value += 1
    return max(1, min(5, value))


def _risk_statement(requirement: str, area: str) -> str:
    text = requirement or "The requirement behavior"
    return f"{text} may fail in the {area.lower()} area and produce incorrect observable behavior or state."


def _design_response(area: str, priority: str) -> str:
    if priority == "High":
        return f"Use risk-prioritized negative, boundary, decision, and state checks for {area}."
    if priority == "Medium":
        return f"Use representative positive and negative checks for {area}."
    return f"Use smoke or representative checks for {area}."


def _risk_category(row: dict[str, Any]) -> str:
    text = " ".join(str(value) for value in row.values()).lower()
    if _matches(text, "auth", "session", "permission", "role", "owner", "xss", "script", "privacy", "message"):
        return "Security"
    if _matches(text, "latency", "throughput", "performance", "load", "concurrent"):
        return "Performance"
    if _matches(text, "state", "transition", "accepted", "vote", "notification"):
        return "State Consistency"
    return "Functional"


def _residual_risk(priority: str) -> str:
    if priority == "High":
        return "Medium after high-priority controls are tested; monitor regression risk."
    if priority == "Low":
        return "Low residual risk after representative checks."
    return "Low to Medium after core functional and negative tests are executed."


def _matches(text: str, *keywords: str) -> bool:
    content = str(text).lower()
    return any(keyword.lower() in content for keyword in keywords)
