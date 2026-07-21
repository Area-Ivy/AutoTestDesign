from __future__ import annotations

import json
from dataclasses import replace
from typing import Any

from .regeneration import append_regeneration_instructions
from .remote_claude import RemoteClaudeConfig, ensure_remote_skills, extract_json_payload, run_remote_prompt


IMPROVEMENT_SKILL = "evidence-based-improvement"


def suggest_improvements_with_claude(
    coverage_gaps: list[dict[str, Any]],
    traceability_rows: list[dict[str, Any]],
    config: RemoteClaudeConfig,
    remote_workdir: str | None = None,
    regeneration_context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if not coverage_gaps and not traceability_rows:
        raise ValueError("没有可用于改进建议的分析结果。")
    if not config.is_configured():
        raise RuntimeError("Remote Claude Code is not fully configured.")

    runtime_config = replace(config, remote_workdir=(remote_workdir or config.remote_workdir))
    deployed_skills = ensure_remote_skills(runtime_config, [IMPROVEMENT_SKILL])
    prompt = _build_improvement_prompt(coverage_gaps, traceability_rows, regeneration_context=regeneration_context)
    response = run_remote_prompt(prompt, runtime_config, [IMPROVEMENT_SKILL])
    payload = extract_json_payload(response)
    improvements = payload.get("improvements", [])
    if not isinstance(improvements, list):
        raise ValueError("远端改进建议结果格式无效：improvements 必须是数组。")
    return {
        "improvements": improvements,
        "deployed_skills": deployed_skills,
        "_raw_response": response,
    }


def _build_improvement_prompt(
    coverage_gaps: list[dict[str, Any]],
    traceability_rows: list[dict[str, Any]],
    regeneration_context: dict[str, Any] | None = None,
) -> str:
    payload_blob = json.dumps(
        {
            "coverage_gaps": coverage_gaps,
            "traceability_rows": traceability_rows,
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )
    schema_blob = json.dumps(
        {
            "improvements": [
                {
                    "evidence": "COV-FR10-006 is Uncovered.",
                    "improvement_action": "Add test case TC-FR10-006.",
                    "new_test_case": "Verify that a deleted user with correct password cannot receive a token.",
                }
            ]
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )
    prompt = (
        "Apply the evidence-based-improvement skill to these coverage gaps and traceability rows. "
        f"Output schema: {schema_blob}. "
        f"Input: {payload_blob}"
    )
    return append_regeneration_instructions(prompt, regeneration_context)
