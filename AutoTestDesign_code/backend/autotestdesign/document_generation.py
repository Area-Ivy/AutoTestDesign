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


TEST_PLAN_SKILL = "ieee829-test-plan"
TEST_DESIGN_SKILL = "ieee829-test-design"
IEEE829_ASSEMBLY_SKILL = "ieee829-document-assembly"
CANONICAL_WORKFLOW_RULE = (
    "Requirements -> Risk Analysis -> Test Plan -> Overview Design -> "
    "Coverage / Black-box / Detailed Test Cases -> Traceability Matrix -> Export"
)
PRIMARY_TEST_TECHNIQUES = [
    "Equivalence Partitioning",
    "Boundary Value Analysis",
    "Decision Table Testing",
]


def generate_test_plan_with_claude(
    *,
    structured_requirements: list[dict[str, Any]],
    risk_analysis: list[dict[str, Any]],
    config: RemoteClaudeConfig,
    target_module: str = "Bootcamp Q&A",
    designer_intent: str = "",
    raw_requirements: str = "",
    selected_techniques: list[str] | None = None,
    detailed_case_strategy: str = "solution1",
    language: str = "en-US",
    remote_workdir: str | None = None,
    regeneration_context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if not config.is_configured():
        raise RuntimeError("Remote Claude Code is not fully configured.")

    runtime_config = replace(config, remote_workdir=(remote_workdir or config.remote_workdir))
    deployed_skills = ensure_remote_skills(runtime_config, [TEST_PLAN_SKILL])
    prompt = _build_test_plan_prompt(
        structured_requirements=structured_requirements,
        risk_analysis=risk_analysis,
        target_module=target_module,
        designer_intent=designer_intent,
        raw_requirements=raw_requirements,
        selected_techniques=selected_techniques or [],
        detailed_case_strategy=detailed_case_strategy,
        language=language,
        regeneration_context=regeneration_context,
    )
    response = run_remote_prompt(prompt, runtime_config, [TEST_PLAN_SKILL])
    payload = extract_json_payload(response)
    plan = payload.get("test_plan")
    if not isinstance(plan, dict):
        raise ValueError("Invalid remote test plan result: test_plan must be an object.")
    return {"test_plan": plan, "deployed_skills": deployed_skills, "_raw_response": response}


def generate_test_design_specification_with_claude(
    *,
    structured_requirements: list[dict[str, Any]],
    risk_analysis: list[dict[str, Any]],
    coverage_items: list[dict[str, Any]],
    coverage_mappings: list[dict[str, Any]],
    detailed_test_cases: list[dict[str, Any]],
    all_detailed_solutions: dict[str, Any] | None = None,
    solution_summary: list[dict[str, Any]] | None = None,
    config: RemoteClaudeConfig,
    target_module: str = "Bootcamp Q&A",
    designer_intent: str = "",
    selected_techniques: list[str] | None = None,
    detailed_case_strategy: str = "solution1",
    language: str = "en-US",
    remote_workdir: str | None = None,
    regeneration_context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if not config.is_configured():
        raise RuntimeError("Remote Claude Code is not fully configured.")

    runtime_config = replace(config, remote_workdir=(remote_workdir or config.remote_workdir))
    deployed_skills = ensure_remote_skills(runtime_config, [TEST_DESIGN_SKILL])
    prompt = _build_test_design_prompt(
        structured_requirements=structured_requirements,
        risk_analysis=risk_analysis,
        coverage_items=coverage_items,
        coverage_mappings=coverage_mappings,
        detailed_test_cases=detailed_test_cases,
        all_detailed_solutions=all_detailed_solutions or {},
        solution_summary=solution_summary or [],
        target_module=target_module,
        designer_intent=designer_intent,
        selected_techniques=selected_techniques or [],
        detailed_case_strategy=detailed_case_strategy,
        language=language,
        regeneration_context=regeneration_context,
    )
    response = run_remote_prompt(prompt, runtime_config, [TEST_DESIGN_SKILL])
    payload = extract_json_payload(response)
    design = payload.get("test_design_specification")
    if not isinstance(design, dict):
        raise ValueError("Invalid remote test design result: test_design_specification must be an object.")
    return {"test_design_specification": design, "deployed_skills": deployed_skills, "_raw_response": response}


def assemble_ieee829_document_with_claude(
    *,
    test_plan: dict[str, Any],
    test_design_specification: dict[str, Any],
    structured_requirements: list[dict[str, Any]],
    risk_analysis: list[dict[str, Any]],
    black_box_test_cases: list[dict[str, Any]],
    coverage_items: list[dict[str, Any]],
    coverage_mappings: list[dict[str, Any]],
    detailed_test_cases: list[dict[str, Any]],
    all_detailed_solutions: dict[str, Any] | None = None,
    solution_summary: list[dict[str, Any]] | None = None,
    result_analysis: dict[str, Any],
    config: RemoteClaudeConfig,
    target_module: str = "Bootcamp Q&A",
    language: str = "en-US",
    remote_workdir: str | None = None,
    regeneration_context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if not config.is_configured():
        raise RuntimeError("Remote Claude Code is not fully configured.")

    runtime_config = replace(config, remote_workdir=(remote_workdir or config.remote_workdir))
    deployed_skills = ensure_remote_skills(runtime_config, [IEEE829_ASSEMBLY_SKILL])
    prompt = _build_ieee829_document_prompt(
        test_plan=test_plan,
        test_design_specification=test_design_specification,
        structured_requirements=structured_requirements,
        risk_analysis=risk_analysis,
        black_box_test_cases=black_box_test_cases,
        coverage_items=coverage_items,
        coverage_mappings=coverage_mappings,
        detailed_test_cases=detailed_test_cases,
        all_detailed_solutions=all_detailed_solutions or {},
        solution_summary=solution_summary or [],
        result_analysis=result_analysis,
        target_module=target_module,
        language=language,
        regeneration_context=regeneration_context,
    )
    response = run_remote_prompt(prompt, runtime_config, [IEEE829_ASSEMBLY_SKILL])
    payload = extract_json_payload(response)
    document = payload.get("integrated_ieee829_document")
    if not isinstance(document, dict) or not isinstance(document.get("markdown"), str):
        raise ValueError("Invalid remote integrated document result: integrated_ieee829_document.markdown must be a string.")
    return {"integrated_ieee829_document": document, "deployed_skills": deployed_skills, "_raw_response": response}


def _build_test_plan_prompt(
    *,
    structured_requirements: list[dict[str, Any]],
    risk_analysis: list[dict[str, Any]],
    target_module: str,
    designer_intent: str,
    raw_requirements: str,
    selected_techniques: list[str],
    detailed_case_strategy: str,
    language: str,
    regeneration_context: dict[str, Any] | None = None,
) -> str:
    payload = json.dumps(
        {
            "language": language,
            "target_module": target_module,
            "designer_intent": designer_intent,
            "raw_requirements": raw_requirements,
            "selected_techniques": selected_techniques,
            "detailed_case_strategy": detailed_case_strategy,
            "system_design_contract": {
                "canonical_workflow": CANONICAL_WORKFLOW_RULE,
                "primary_test_techniques": PRIMARY_TEST_TECHNIQUES,
                "overview_design_position": "after risk analysis and before coverage, black-box, and detailed-test generation",
            },
            "structured_requirements": structured_requirements,
            "risk_analysis": risk_analysis,
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )
    schema = json.dumps(
        {
            "test_plan": {
                "document_type": "Test Plan",
                "language": language,
                "identifier": "TP-BOOTCAMP-QA-001",
                "title": "Test Plan",
                "plan_context": {
                    "target_module": "Bootcamp Q&A",
                    "designer_intent": "English prose",
                    "source_basis": "English prose",
                    "evidence_level": "English prose",
                },
                "scope": {
                    "in_scope": ["English item"],
                    "out_of_scope": ["English item"],
                    "assumptions": ["English item"],
                },
                "test_basis": {
                    "requirements_source": "English prose",
                    "risk_source": "English prose",
                    "selected_techniques": PRIMARY_TEST_TECHNIQUES,
                    "detailed_case_strategy": "Atomic Coverage Isolation",
                },
                "test_strategy": {
                    "approach": "English prose",
                    "prioritization_rule": "English prose",
                    "technique_use": "English prose",
                },
                "workflow_plan": [
                    {
                        "stage_order": 1,
                        "stage": "Requirement Structuring",
                        "purpose": "English prose",
                        "entry_inputs": ["English item"],
                        "exit_outputs": ["English item"],
                        "review_gate": "English prose",
                    }
                ],
                "entry_criteria": ["English item"],
                "exit_criteria": ["English item"],
                "suspension_resumption_criteria": ["English item"],
                "deliverables": [
                    {
                        "artifact": "English artifact name",
                        "produced_by_stage": "English stage",
                        "acceptance_rule": "English prose",
                    }
                ],
                "environment_and_data_needs": ["English item"],
                "roles_and_responsibilities": [
                    {
                        "role": "English role",
                        "responsibilities": ["English item"],
                    }
                ],
                "schedule_model": [
                    {
                        "phase": "English phase",
                        "sequence_rule": "English prose",
                        "dependency": "English prose",
                    }
                ],
                "risk_controls": [
                    {
                        "risk_id": "QA-R-001",
                        "concern": "English prose",
                        "contingency": "English prose",
                    }
                ],
                "review_and_approval": [
                    {
                        "checkpoint": "English checkpoint",
                        "approver": "English role",
                        "evidence_required": "English prose",
                    }
                ],
            }
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )
    prompt = (
        "Apply the ieee829-test-plan skill. Generate an English Test Plan and keep JSON keys in English.\n"
        f"Fixed AutoTestDesign workflow: {CANONICAL_WORKFLOW_RULE}. "
        f"Fixed primary techniques: {', '.join(PRIMARY_TEST_TECHNIQUES)}. "
        "These system-design rules are invariant and must not be changed based on requirement content.\n"
        "The Test Plan derives from designer intent, raw requirements, target module, scope, selected techniques, and available evidence. "
        "Use the redesigned structured fields: plan_context, scope, test_basis, test_strategy, workflow_plan, criteria, deliverables, environment/data needs, roles, schedule model, risk controls, and review gates. "
        "It must not require complete source code, coverage items, detailed cases, execution logs, or defects.\n"
        "Return the final answer in this exact stdout shape:\n"
        f"{JSON_OUTPUT_START}\n"
        "{...valid JSON object...}\n"
        f"{JSON_OUTPUT_END}\n"
        "Do not output markdown fences, comments, summaries, or text outside the markers.\n"
        f"Output schema: {schema}.\n"
        f"Input JSON: {payload}"
    )
    return append_regeneration_instructions(prompt, regeneration_context)


def _build_test_design_prompt(
    *,
    structured_requirements: list[dict[str, Any]],
    risk_analysis: list[dict[str, Any]],
    coverage_items: list[dict[str, Any]],
    coverage_mappings: list[dict[str, Any]],
    detailed_test_cases: list[dict[str, Any]],
    all_detailed_solutions: dict[str, Any] | None = None,
    solution_summary: list[dict[str, Any]] | None = None,
    target_module: str,
    designer_intent: str,
    selected_techniques: list[str],
    detailed_case_strategy: str,
    language: str,
    regeneration_context: dict[str, Any] | None = None,
) -> str:
    payload = json.dumps(
        {
            "language": language,
            "target_module": target_module,
            "designer_intent": designer_intent,
            "selected_techniques": selected_techniques,
            "detailed_case_strategy": detailed_case_strategy,
            "system_design_contract": {
                "canonical_workflow": CANONICAL_WORKFLOW_RULE,
                "primary_test_techniques": PRIMARY_TEST_TECHNIQUES,
                "overview_design_position": "after risk analysis and before coverage, black-box, and detailed-test generation",
                "downstream_artifacts_are_optional_context": True,
            },
            "structured_requirements": structured_requirements,
            "risk_analysis": risk_analysis,
            "coverage_items": coverage_items,
            "coverage_mappings": coverage_mappings,
            "detailed_test_cases": detailed_test_cases,
            "all_detailed_solutions": all_detailed_solutions or {},
            "solution_summary": solution_summary or [],
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )
    schema = json.dumps(
        {
            "test_design_specification": {
                "document_type": "Overview Design",
                "language": language,
                "identifier": "TDS-BOOTCAMP-QA-001",
                "title": "Overview Design",
                "design_context": {
                    "target_module": "Bootcamp Q&A",
                    "objective": "English prose",
                    "designer_intent": "English prose",
                    "workflow_rule": CANONICAL_WORKFLOW_RULE,
                },
                "design_scope": {
                    "features_covered": ["English item"],
                    "requirement_ids": ["QA-FR-01"],
                    "risk_ids": ["QA-R-001"],
                },
                "design_inputs": {
                    "structured_requirement_count": 1,
                    "risk_count": 1,
                    "coverage_item_count": 0,
                    "coverage_mapping_count": 0,
                    "detailed_test_case_count": 0,
                    "selected_techniques": PRIMARY_TEST_TECHNIQUES,
                },
                "workflow_design": [
                    {
                        "stage_order": 1,
                        "stage": "Requirement Structuring",
                        "input_artifacts": ["English artifact"],
                        "design_rule": "English prose",
                        "output_artifacts": ["English artifact"],
                    }
                ],
                "requirement_risk_trace": [
                    {
                        "requirement_id": "QA-FR-01",
                        "risk_id": "QA-R-001",
                        "priority": "High",
                        "feature": "English prose",
                        "design_response": "English prose",
                    }
                ],
                "technique_design": [
                    {
                        "technique": "Equivalence Partitioning",
                        "suitability": "English prose",
                        "coverage_dimension": "Equivalence Class",
                        "output_label_prefix": "EP",
                    }
                ],
                "coverage_model": {
                    "id_policy": "English prose",
                    "mapping_policy": "English prose",
                    "coverage_item_count": 88,
                    "coverage_mapping_count": 88,
                    "required_fields": ["coverage_item_id", "requirement_id", "risk_id", "coverage_label", "test_point", "test_method", "source_test_case_ids"],
                },
                "detailed_case_model": {
                    "mode": "solution4",
                    "name": "Balanced Coverage Suite",
                    "detailed_test_case_count": 30,
                    "available_solutions": ["solution1", "solution2", "solution3", "solution4"],
                    "solution_summary": [],
                    "generation_rule": "English prose describing the selected named detailed-test solution.",
                    "required_fields": ["test_case_id", "source_black_box_case_ids", "covered_coverage_items", "preconditions", "steps", "test_data", "expected_result", "isolation_strategy", "priority"],
                },
                "pass_fail_oracle_model": ["English item"],
                "review_controls": ["English item"],
                "result_analysis_model": {
                    "basis": "English prose",
                    "input_artifacts": ["coverage_items", "coverage_mappings", "detailed_test_cases"],
                    "must_not_invent": ["execution results", "defect status", "production pass rate"],
                },
                "assumptions_and_constraints": ["English item"],
            }
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )
    prompt = (
        "Apply the ieee829-test-design skill. Generate the front-loaded Overview Design as the project test design block, not as a generic summary.\n"
        f"Fixed AutoTestDesign workflow: {CANONICAL_WORKFLOW_RULE}. "
        f"Fixed primary techniques: {', '.join(PRIMARY_TEST_TECHNIQUES)}. "
        "These system-design rules are invariant and must not be changed based on requirement content.\n"
        "Write English prose. The Overview Design depends on structured requirements and risk analysis. Coverage items, coverage mappings, detailed test cases, all_detailed_solutions, and solution_summary are optional downstream context only; do not require them and do not invent them when absent. "
        "When all_detailed_solutions or solution_summary is provided, describe the Detailed Test Case model with fixed names such as Atomic Coverage Isolation and Balanced Coverage Suite. "
        "Use the redesigned overview fields: design_context, design_scope, design_inputs, workflow_design, requirement_risk_trace, technique_design, coverage_model, detailed_case_model, pass_fail_oracle_model, review_controls, result_analysis_model, and assumptions_and_constraints.\n"
        "Black-box test cases do not contain coverage_item_id; coverage traceability is expressed by coverage_mappings.\n"
        "Return English prose with English JSON keys in this exact stdout shape:\n"
        f"{JSON_OUTPUT_START}\n"
        "{...valid JSON object...}\n"
        f"{JSON_OUTPUT_END}\n"
        "Do not output markdown fences, comments, summaries, or text outside the markers.\n"
        f"Output schema: {schema}.\n"
        f"Input JSON: {payload}"
    )
    return append_regeneration_instructions(prompt, regeneration_context)


def _build_ieee829_document_prompt(
    *,
    test_plan: dict[str, Any],
    test_design_specification: dict[str, Any],
    structured_requirements: list[dict[str, Any]],
    risk_analysis: list[dict[str, Any]],
    black_box_test_cases: list[dict[str, Any]],
    coverage_items: list[dict[str, Any]],
    coverage_mappings: list[dict[str, Any]],
    detailed_test_cases: list[dict[str, Any]],
    all_detailed_solutions: dict[str, Any] | None = None,
    solution_summary: list[dict[str, Any]] | None = None,
    result_analysis: dict[str, Any],
    target_module: str,
    language: str,
    regeneration_context: dict[str, Any] | None = None,
) -> str:
    payload = json.dumps(
        {
            "language": language,
            "target_module": target_module,
            "test_plan": test_plan,
            "test_design_specification": test_design_specification,
            "structured_requirements": structured_requirements,
            "risk_analysis": risk_analysis,
            "black_box_test_cases": black_box_test_cases,
            "coverage_items": coverage_items,
            "coverage_mappings": coverage_mappings,
            "detailed_test_cases": detailed_test_cases,
            "all_detailed_solutions": all_detailed_solutions or {},
            "solution_summary": solution_summary or [],
            "result_analysis": result_analysis,
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )
    schema = json.dumps(
        {
            "integrated_ieee829_document": {
                "title": "Integrated Test Documentation",
                "format": "Test Documentation",
                "language": language,
                "markdown": "# English Markdown document",
                "sections": ["Test Plan", "Overview Design", "Detailed Test Case Solutions"],
            }
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )
    prompt = (
        "Apply the ieee829-document-assembly skill. Assemble one English Markdown document from the provided blocks and workflow evidence.\n"
        f"Use the fixed AutoTestDesign workflow when explaining document order: {CANONICAL_WORKFLOW_RULE}. "
        "Use the section order: Test Plan, Overview Design, Requirements, Risk, Black Box, Coverage, Detailed Test Case Solutions, Traceability Matrix/Test Summary. "
        "If all_detailed_solutions or solution_summary is provided, section 7 must describe the selected detailed cases and the provided named solution variants.\n"
        "Keep black-box rows free of coverage fields. Do not invent execution results.\n"
        "Return English JSON keys and English markdown content in this exact stdout shape:\n"
        f"{JSON_OUTPUT_START}\n"
        "{...valid JSON object...}\n"
        f"{JSON_OUTPUT_END}\n"
        "Do not output markdown fences, comments, summaries, or text outside the markers.\n"
        f"Output schema: {schema}.\n"
        f"Input JSON: {payload}"
    )
    return append_regeneration_instructions(prompt, regeneration_context)
