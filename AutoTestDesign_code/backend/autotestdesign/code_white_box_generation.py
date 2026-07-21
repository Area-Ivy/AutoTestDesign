from __future__ import annotations

import json
from dataclasses import replace
from typing import Any

from .remote_claude import RemoteClaudeConfig, ensure_remote_skills, extract_json_payload, run_remote_prompt


CODE_WHITE_BOX_SKILL = "code-white-box-test-design"


def generate_code_white_box_tests_with_claude(
    structured_requirements: list[dict[str, Any]],
    white_box_coverage_items: list[dict[str, Any]],
    config: RemoteClaudeConfig,
    remote_workdir: str,
    code_scope: str | None = None,
) -> dict[str, Any]:
    if not structured_requirements:
        raise ValueError("没有可用于白盒分析的结构化需求。")
    if not white_box_coverage_items:
        raise ValueError("没有可用于白盒分析的白盒覆盖项。")
    if not str(remote_workdir or "").strip():
        raise ValueError("请先指定 Claude Code 的项目工作区。")
    if not config.is_configured():
        raise RuntimeError("Remote Claude Code is not fully configured.")

    normalized_requirements = [
        _normalize_structured_requirement_input(item, index)
        for index, item in enumerate(structured_requirements, start=1)
        if isinstance(item, dict)
    ]
    normalized_coverage_items = [
        _normalize_coverage_item_input(item, index)
        for index, item in enumerate(white_box_coverage_items, start=1)
        if isinstance(item, dict)
    ]
    if not normalized_requirements:
        raise ValueError("结构化需求为空，无法进行白盒分析。")
    if not normalized_coverage_items:
        raise ValueError("白盒覆盖项为空，无法进行白盒分析。")

    runtime_config = replace(config, remote_workdir=remote_workdir)
    deployed_skills = ensure_remote_skills(runtime_config, [CODE_WHITE_BOX_SKILL])
    prompt = _build_white_box_prompt(
        structured_requirements=normalized_requirements,
        white_box_coverage_items=normalized_coverage_items,
        remote_workdir=remote_workdir,
        code_scope=code_scope or "",
    )
    response = run_remote_prompt(prompt, runtime_config, [CODE_WHITE_BOX_SKILL])
    payload = extract_json_payload(response)
    items = payload.get("white_box_test_artifacts", [])
    if not isinstance(items, list):
        raise ValueError("远端白盒分析结果格式无效：white_box_test_artifacts 必须是数组。")

    white_box_test_artifacts = [
        _normalize_white_box_artifact(item, index)
        for index, item in enumerate(items, start=1)
        if isinstance(item, dict)
    ]
    white_box_test_artifacts.sort(key=_sort_key_for_white_box_artifact)
    return {
        "white_box_test_artifacts": white_box_test_artifacts,
        "deployed_skills": deployed_skills,
        "_raw_response": response,
    }


def _normalize_structured_requirement_input(item: dict[str, Any], index: int) -> dict[str, Any]:
    requirement_id = str(item.get("id") or f"REQ-{index:03d}").strip() or f"REQ-{index:03d}"
    return {
        "id": requirement_id,
        "requirement_description": str(item.get("requirement_description", "")).strip(),
        "conditions": _normalize_text_array(item.get("conditions")),
        "expected_actions": _normalize_text_array(item.get("expected_actions")),
        "risk_score": _normalize_int(item.get("risk_score"), 50),
        "test_priority": _normalize_priority(item.get("test_priority")),
    }


def _normalize_coverage_item_input(item: dict[str, Any], index: int) -> dict[str, Any]:
    return {
        "id": str(item.get("id") or f"WBC-{index:03d}").strip() or f"WBC-{index:03d}",
        "requirement_id": str(item.get("requirement_id", "")).strip(),
        "branch_or_path": str(item.get("branch_or_path", "")).strip(),
        "coverage_dimension": str(item.get("coverage_dimension", "")).strip(),
        "source_file": str(item.get("source_file", "")).strip(),
        "source_symbol": str(item.get("source_symbol", "")).strip(),
        "code_evidence": str(item.get("code_evidence", "")).strip(),
        "test_priority": _normalize_priority(item.get("test_priority")),
    }


def _build_white_box_prompt(
    structured_requirements: list[dict[str, Any]],
    white_box_coverage_items: list[dict[str, Any]],
    remote_workdir: str,
    code_scope: str,
) -> str:
    payload_blob = json.dumps(
        {
            "structured_requirements": structured_requirements,
            "white_box_coverage_items": white_box_coverage_items,
            "remote_workdir": remote_workdir,
            "code_scope": code_scope,
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )
    schema_blob = json.dumps(
        {
            "white_box_test_artifacts": [
                {
                    "id": "WB-FR10-001",
                    "requirement_id": "FR-10",
                    "related_coverage_items": ["WBC-FR10-002"],
                    "source_file": "backend/auth/login_service.py",
                    "source_symbol": "LoginService.authenticate",
                    "branch_or_path": "deleted user branch after credential validation",
                    "code_evidence": "The implementation checks user.status == 'deleted' before issuing a token.",
                    "technique_type": "Branch Coverage",
                    "test_steps": [
                        "Create a deleted user with a valid password hash.",
                        "Call the login entrypoint with correct credentials.",
                        "Observe the rejected control-flow branch.",
                    ],
                    "test_data": ["username: deleted_user", "password: CorrectPwd123", "user_status: deleted"],
                    "preconditions": ["User account exists", "User status is 'deleted'"],
                    "expected_result": "The login path returns a rejection result and does not issue a token.",
                    "test_priority": "High",
                }
            ]
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )
    scope_hint = f"Code scope hint: {json.dumps(code_scope, ensure_ascii=False)}. " if code_scope else ""
    return (
        "Apply the code-white-box-test-design skill. "
        f"Workspace: {json.dumps(remote_workdir, ensure_ascii=False)}. {scope_hint}"
        f"Output schema: {schema_blob}. "
        f"Input: {payload_blob}"
    )


def _normalize_white_box_artifact(item: dict[str, Any], index: int) -> dict[str, Any]:
    requirement_id = str(item.get("requirement_id", "")).strip()
    artifact_id = str(item.get("id") or f"WB-{requirement_id or 'REQ'}-{index:03d}").strip() or f"WB-{requirement_id or 'REQ'}-{index:03d}"
    return {
        "id": artifact_id,
        "requirement_id": requirement_id,
        "related_coverage_items": _normalize_text_array(item.get("related_coverage_items")),
        "source_file": str(item.get("source_file", "")).strip(),
        "source_symbol": str(item.get("source_symbol", "")).strip(),
        "branch_or_path": str(item.get("branch_or_path", "")).strip(),
        "code_evidence": str(item.get("code_evidence", "")).strip(),
        "technique_type": _normalize_technique_type(item.get("technique_type")),
        "test_steps": _normalize_text_array(item.get("test_steps")),
        "test_data": _normalize_text_array(item.get("test_data")),
        "preconditions": _normalize_text_array(item.get("preconditions")),
        "expected_result": str(item.get("expected_result", "")).strip(),
        "test_priority": _normalize_priority(item.get("test_priority")),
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


def _normalize_int(value: Any, default: int) -> int:
    try:
        return int(round(float(value)))
    except (TypeError, ValueError):
        return default


def _sort_key_for_white_box_artifact(item: dict[str, Any]) -> tuple[int, str, str]:
    priority_rank = {"High": 0, "Medium": 1, "Low": 2}
    return (
        priority_rank.get(_normalize_priority(item.get("test_priority")), 1),
        str(item.get("requirement_id", "")),
        str(item.get("id", "")),
    )


def _normalize_technique_type(value: Any) -> str:
    text = str(value or "").strip().lower()
    if "statement" in text or "语句" in text:
        return "Statement Coverage"
    if "branch" in text or "分支" in text:
        return "Branch Coverage"
    if "path" in text or "路径" in text:
        return "Path Coverage"
    if "mcdc" in text or "条件判定" in text:
        return "MCDC Coverage"
    if "condition" in text or "条件" in text:
        return "Condition Coverage"
    return "Branch Coverage"
