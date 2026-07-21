from __future__ import annotations

import json
from dataclasses import replace
from typing import Any

from .remote_claude import RemoteClaudeConfig, ensure_remote_skills, extract_json_payload, run_remote_prompt


WHITE_BOX_COVERAGE_SKILL = "white-box-coverage-generation"


def generate_white_box_coverage_items_with_claude(
    structured_requirements: list[dict[str, Any]],
    coverage_items: list[dict[str, Any]] | None,
    config: RemoteClaudeConfig,
    remote_workdir: str,
    code_scope: str | None = None,
) -> dict[str, Any]:
    if not structured_requirements:
        raise ValueError("没有可用于白盒覆盖分析的结构化需求。")
    if not str(remote_workdir or "").strip():
        raise ValueError("请先指定 Claude Code 的项目工作区。")
    if not config.is_configured():
        raise RuntimeError("Remote Claude Code is not fully configured.")

    runtime_config = replace(config, remote_workdir=remote_workdir)
    deployed_skills = ensure_remote_skills(runtime_config, [WHITE_BOX_COVERAGE_SKILL])
    effective_coverage = coverage_items or []
    prompt = _build_white_box_coverage_prompt(structured_requirements, effective_coverage, remote_workdir, code_scope or "")
    response = run_remote_prompt(prompt, runtime_config, [WHITE_BOX_COVERAGE_SKILL])
    payload = extract_json_payload(response)
    items = payload.get("white_box_coverage_items", [])
    if not isinstance(items, list):
        raise ValueError("远端白盒覆盖结果格式无效：white_box_coverage_items 必须是数组。")

    white_box_coverage_items = [
        _normalize_white_box_coverage_item(item, index)
        for index, item in enumerate(items, start=1)
        if isinstance(item, dict)
    ]
    white_box_coverage_items.sort(key=_sort_key_for_white_box_coverage_item)
    return {
        "white_box_coverage_items": white_box_coverage_items,
        "deployed_skills": deployed_skills,
        "_raw_response": response,
    }


def _build_white_box_coverage_prompt(
    structured_requirements: list[dict[str, Any]],
    coverage_items: list[dict[str, Any]],
    remote_workdir: str,
    code_scope: str,
) -> str:
    payload_blob = json.dumps(
        {
            "structured_requirements": structured_requirements,
            "coverage_items": coverage_items,
            "remote_workdir": remote_workdir,
            "code_scope": code_scope,
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )
    schema_blob = json.dumps(
        {
            "white_box_coverage_items": [
                {
                    "id": "WBC-FR10-001",
                    "requirement_id": "FR-10",
                    "source_file": "backend/auth/login_service.py",
                    "source_symbol": "LoginService.authenticate",
                    "branch_or_path": "deleted user guard branch",
                    "coverage_dimension": "Branch",
                    "code_evidence": "The code checks user.status == 'deleted' before token issuance.",
                    "line_number": "login_service.py:42",
                    "complexity": 3,
                    "test_priority": "High",
                    "linked_white_box_tests": [],
                    "input_conditions": "user.status == 'deleted', valid credentials supplied",
                    "expected_path_outcome": "Login request is rejected with an appropriate error; no session token is issued",
                    "risk_level": "High",
                }
            ]
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )
    return (
        "Apply the white-box-coverage-generation skill. "
        f"Workspace: {json.dumps(remote_workdir, ensure_ascii=False)}. "
        f"Code scope hint: {json.dumps(code_scope or '', ensure_ascii=False)}. "
        f"Output schema: {schema_blob}. "
        f"Input: {payload_blob}"
    )


def _normalize_white_box_coverage_item(item: dict[str, Any], index: int) -> dict[str, Any]:
    requirement_id = str(item.get("requirement_id", "")).strip()
    return {
        "id": str(item.get("id") or f"WBC-{requirement_id or 'REQ'}-{index:03d}").strip() or f"WBC-{requirement_id or 'REQ'}-{index:03d}",
        "requirement_id": requirement_id,
        "source_file": str(item.get("source_file", "")).strip(),
        "source_symbol": str(item.get("source_symbol", "")).strip(),
        "branch_or_path": str(item.get("branch_or_path", "")).strip(),
        "coverage_dimension": str(item.get("coverage_dimension", "")).strip(),
        "code_evidence": str(item.get("code_evidence", "")).strip(),
        "line_number": str(item.get("line_number", "")).strip(),
        "complexity": _normalize_complexity(item.get("complexity")),
        "test_priority": _normalize_priority(item.get("test_priority")),
        "linked_white_box_tests": _normalize_text_array(item.get("linked_white_box_tests")),
        "input_conditions": str(item.get("input_conditions", "")).strip(),
        "expected_path_outcome": str(item.get("expected_path_outcome", "")).strip(),
        "risk_level": _normalize_priority(item.get("risk_level")),
    }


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


def _sort_key_for_white_box_coverage_item(item: dict[str, Any]) -> tuple[int, str, str]:
    priority_rank = {"High": 0, "Medium": 1, "Low": 2}
    return (
        priority_rank.get(_normalize_priority(item.get("test_priority")), 1),
        str(item.get("requirement_id", "")),
        str(item.get("id", "")),
    )


def _normalize_complexity(value: Any) -> int:
    try:
        return max(0, int(float(value)))
    except (TypeError, ValueError):
        return 0
