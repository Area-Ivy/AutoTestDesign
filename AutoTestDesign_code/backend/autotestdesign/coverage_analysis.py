from __future__ import annotations

import json
from dataclasses import replace
from typing import Any

from .remote_claude import RemoteClaudeConfig, ensure_remote_skills, extract_json_payload, run_remote_prompt


COVERAGE_ANALYSIS_SKILL = "coverage-analysis"


def analyze_coverage_with_claude(
    coverage_items: list[dict[str, Any]],
    black_box_test_cases: list[dict[str, Any]],
    state_test_sequences: list[dict[str, Any]] | None,
    white_box_test_artifacts: list[dict[str, Any]] | None,
    config: RemoteClaudeConfig,
    remote_workdir: str | None = None,
    coverage_mappings: list[dict[str, Any]] | None = None,
    detailed_test_cases: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    if not coverage_items:
        raise ValueError("没有可用于分析的覆盖项。")
    if not config.is_configured():
        raise RuntimeError("Remote Claude Code is not fully configured.")

    runtime_config = replace(config, remote_workdir=(remote_workdir or config.remote_workdir))
    deployed_skills = ensure_remote_skills(runtime_config, [COVERAGE_ANALYSIS_SKILL])
    prompt = _build_coverage_analysis_prompt(
        coverage_items,
        black_box_test_cases,
        state_test_sequences or [],
        white_box_test_artifacts or [],
        coverage_mappings or [],
        detailed_test_cases or [],
    )
    response = run_remote_prompt(prompt, runtime_config, [COVERAGE_ANALYSIS_SKILL])
    payload = extract_json_payload(response)
    summary = payload.get("coverage_summary", {})
    gaps = payload.get("coverage_gaps", [])
    traceability_rows = payload.get("traceability_rows", [])
    technique_summary = payload.get("technique_summary", [])
    mapping_matrix = payload.get("mapping_matrix", [])
    if not isinstance(summary, dict):
        raise ValueError("远端覆盖分析结果格式无效：coverage_summary 必须是对象。")
    if not isinstance(gaps, list) or not isinstance(traceability_rows, list):
        raise ValueError("远端覆盖分析结果格式无效。")
    return {
        "coverage_summary": summary,
        "technique_summary": technique_summary if isinstance(technique_summary, list) else [],
        "coverage_gaps": gaps,
        "mapping_matrix": mapping_matrix if isinstance(mapping_matrix, list) else [],
        "traceability_rows": traceability_rows,
        "result_summary": payload.get("result_summary", ""),
        "deployed_skills": deployed_skills,
        "_raw_response": response,
    }


def _build_coverage_analysis_prompt(
    coverage_items: list[dict[str, Any]],
    black_box_test_cases: list[dict[str, Any]],
    state_test_sequences: list[dict[str, Any]],
    white_box_test_artifacts: list[dict[str, Any]],
    coverage_mappings: list[dict[str, Any]] | None = None,
    detailed_test_cases: list[dict[str, Any]] | None = None,
) -> str:
    payload_blob = json.dumps(
        {
            "coverage_items": coverage_items,
            "coverage_mappings": coverage_mappings or [],
            "detailed_test_cases": detailed_test_cases or [],
            "black_box_test_cases": black_box_test_cases,
            "state_test_sequences": state_test_sequences,
            "white_box_test_artifacts": white_box_test_artifacts,
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )
    schema_blob = json.dumps(
        {
            "coverage_summary": {
                "total_coverage_items": 6,
                "covered_coverage_items": 5,
                "uncovered_coverage_items": 1,
                "coverage_rate": 83.3,
                "black_box_test_cases": 6,
                "detailed_test_cases": 5,
            },
            "technique_summary": [
                {
                    "technique": "Boundary Value Analysis",
                    "total_items": 2,
                    "covered_items": 2,
                    "uncovered_items": 0,
                    "coverage_rate": 100.0,
                }
            ],
            "coverage_gaps": [
                {
                    "coverage_id": "CI-006",
                    "coverage_label": "DT-002",
                    "coverage_item": "Missing condition/action rule",
                    "method": "Decision Table Testing",
                    "requirement": "QA-FR-02",
                }
            ],
            "mapping_matrix": [
                {
                    "coverage_id": "CI-001",
                    "coverage_label": "BV-001",
                    "technique": "Boundary Value Analysis",
                    "requirement_id": "QA-FR-01",
                    "test_case_ids": ["TC-BB-002"],
                    "detailed_test_case_ids": ["DTC-001"],
                    "coverage_status": "Covered",
                }
            ],
            "traceability_rows": [
                {
                    "requirement_id": "QA-FR-01",
                    "coverage_item_id": "CI-001",
                    "coverage_label": "BV-001",
                    "test_method": "Equivalence Partitioning",
                    "test_case_ids": "TC-BB-002",
                    "detailed_test_case_ids": "DTC-001",
                    "coverage_status": "Covered",
                }
            ],
            "result_summary": "5/6 coverage items are covered by detailed test cases.",
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )
    prompt = (
        "Apply the coverage-analysis skill to this mapping and detailed-test evidence. "
        "Use coverage_mappings and detailed_test_cases as the authoritative traceability source; "
        "do not require coverage IDs inside black_box_test_cases. "
        f"Output schema: {schema_blob}. "
        f"Input: {payload_blob}"
    )
    return prompt
