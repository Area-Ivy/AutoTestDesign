from __future__ import annotations

import json
from dataclasses import replace
from typing import Any

from .remote_claude import RemoteClaudeConfig, ensure_remote_skills, extract_json_payload, run_remote_prompt


TEST_ORACLE_SKILL = "test-oracle-generation"


def generate_test_oracles_with_claude(
    structured_requirements: list[dict[str, Any]],
    coverage_items: list[dict[str, Any]],
    black_box_test_cases: list[dict[str, Any]],
    config: RemoteClaudeConfig,
    state_test_models: list[dict[str, Any]] | None = None,
    white_box_test_artifacts: list[dict[str, Any]] | None = None,
    remote_workdir: str | None = None,
) -> dict[str, Any]:
    if not structured_requirements:
        raise ValueError("没有可用于测试预言生成的结构化需求。")
    if not black_box_test_cases:
        raise ValueError("没有可用于测试预言生成的测试用例。")
    if not config.is_configured():
        raise RuntimeError("Remote Claude Code is not fully configured.")

    normalized_requirements = [
        _normalize_structured_requirement_input(item, index)
        for index, item in enumerate(structured_requirements, start=1)
        if isinstance(item, dict)
    ]
    normalized_coverage_items = [
        _normalize_coverage_item_input(item, index)
        for index, item in enumerate(coverage_items, start=1)
        if isinstance(item, dict)
    ]
    normalized_test_cases = [
        _normalize_black_box_test_case_input(item, index)
        for index, item in enumerate(black_box_test_cases, start=1)
        if isinstance(item, dict)
    ]
    normalized_state_models = [
        _normalize_state_model_context(item)
        for item in (state_test_models or [])
        if isinstance(item, dict)
    ]
    normalized_white_box_artifacts = [
        _normalize_white_box_context(item)
        for item in (white_box_test_artifacts or [])
        if isinstance(item, dict)
    ]
    if not normalized_requirements:
        raise ValueError("结构化需求为空，无法生成测试预言。")
    if not normalized_test_cases:
        raise ValueError("测试用例为空，无法生成测试预言。")

    runtime_config = replace(config, remote_workdir=(remote_workdir or config.remote_workdir))
    deployed_skills = ensure_remote_skills(runtime_config, [TEST_ORACLE_SKILL])
    prompt = _build_test_oracle_prompt(
        structured_requirements=normalized_requirements,
        coverage_items=normalized_coverage_items,
        black_box_test_cases=normalized_test_cases,
        state_test_models=normalized_state_models,
        white_box_test_artifacts=normalized_white_box_artifacts,
        remote_workdir=runtime_config.remote_workdir,
    )
    response = run_remote_prompt(prompt, runtime_config, [TEST_ORACLE_SKILL])
    payload = extract_json_payload(response)
    items = payload.get("test_oracles", [])
    if not isinstance(items, list):
        raise ValueError("远端测试预言结果格式无效：test_oracles 必须是数组。")

    test_oracles = [
        _normalize_test_oracle(item, index)
        for index, item in enumerate(items, start=1)
        if isinstance(item, dict)
    ]
    test_oracles.sort(key=_sort_key_for_test_oracle)
    return {
        "test_oracles": test_oracles,
        "deployed_skills": deployed_skills,
        "_raw_response": response,
    }


def _normalize_structured_requirement_input(item: dict[str, Any], index: int) -> dict[str, Any]:
    requirement_id = str(item.get("id") or item.get("requirement_id") or item.get("req_id") or f"REQ-{index:03d}").strip() or f"REQ-{index:03d}"
    return {
        "id": requirement_id,
        "requirement_description": str(item.get("requirement_description") or item.get("raw_text") or item.get("description") or item.get("title") or "").strip(),
        "conditions": _normalize_text_array(item.get("conditions")),
        "expected_actions": _normalize_text_array(item.get("expected_actions")),
    }


def _normalize_coverage_item_input(item: dict[str, Any], index: int) -> dict[str, Any]:
    return {
        "id": str(item.get("id") or item.get("item_id") or item.get("coverage_item_id") or f"CI-{index:03d}").strip() or f"CI-{index:03d}",
        "requirement_id": str(item.get("requirement_id") or item.get("req_id") or "").strip(),
        "test_point": str(item.get("test_point") or item.get("description") or "").strip(),
        "suggested_test_method": str(item.get("suggested_test_method") or item.get("test_method") or item.get("technique") or item.get("coverage_criterion") or "").strip(),
        "test_priority": _normalize_priority(item.get("test_priority") or item.get("priority")),
    }


def _normalize_black_box_test_case_input(item: dict[str, Any], index: int) -> dict[str, Any]:
    return {
        "id": str(item.get("id") or item.get("test_id") or item.get("test_case_id") or f"TC-{index:03d}").strip() or f"TC-{index:03d}",
        "requirement_id": str(item.get("requirement_id") or item.get("req_id") or "").strip(),
        "coverage_item_id": _normalize_id_list(item.get("coverage_item_id") or item.get("coverage_item_ids")),
        "test_method": str(item.get("test_method") or item.get("technique") or item.get("method") or "").strip(),
        "preconditions": _normalize_text_array(item.get("preconditions")),
        "test_steps": _normalize_text_array(item.get("test_steps") or item.get("steps")),
        "test_data": _normalize_text_array(item.get("test_data")),
        "expected_result": str(item.get("expected_result") or item.get("expected") or item.get("oracle") or "").strip(),
        "test_priority": _normalize_priority(item.get("test_priority") or item.get("priority")),
    }


def _normalize_state_model_context(item: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": str(item.get("id", "")).strip(),
        "requirement_id": str(item.get("requirement_id", "")).strip(),
        "states": _normalize_text_array(item.get("states")),
        "transitions": item.get("transitions", []),
        "generated_sequences": item.get("generated_sequences", []),
    }


def _normalize_white_box_context(item: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": str(item.get("id", "")).strip(),
        "requirement_id": str(item.get("requirement_id", "")).strip(),
        "related_coverage_items": _normalize_text_array(item.get("related_coverage_items")),
        "source_file": str(item.get("source_file", "")).strip(),
        "source_symbol": str(item.get("source_symbol", "")).strip(),
        "branch_or_path": str(item.get("branch_or_path", "")).strip(),
        "code_evidence": str(item.get("code_evidence", "")).strip(),
        "expected_result": str(item.get("expected_result", "")).strip(),
    }


def _build_test_oracle_prompt(
    structured_requirements: list[dict[str, Any]],
    coverage_items: list[dict[str, Any]],
    black_box_test_cases: list[dict[str, Any]],
    state_test_models: list[dict[str, Any]],
    white_box_test_artifacts: list[dict[str, Any]],
    remote_workdir: str,
) -> str:
    payload_blob = json.dumps(
        {
            "structured_requirements": structured_requirements,
            "coverage_items": coverage_items,
            "black_box_test_cases": black_box_test_cases,
            "state_test_models": state_test_models,
            "white_box_test_artifacts": white_box_test_artifacts,
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )
    schema_blob = json.dumps(
        {
            "test_oracles": [
                {
                    "id": "ORACLE-FR10-001",
                    "test_case_id": "",
                    "requirement_id": "FR-10",
                    "coverage_item_id": "",
                    "test_data": [
                        "username: deleted_user",
                        "password: CorrectPwd123",
                        "user_status: deleted",
                    ],
                    "expected_result": "The system rejects login, does not create a session, and does not issue a token.",
                    "oracle_basis": "Source code at auth/login.py:42 checks user.status == 'deleted' and raises LoginRejected; FR-10 also states deleted users cannot log in.",
                    "confidence": "High",
                    "review_required": False,
                }
            ]
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )
    return (
        "Apply the test-oracle-generation skill. "
        "Use requirement_id and test_data as the primary oracle inputs. "
        "test_case_id and coverage_item_id are legacy traceability hints only and may be empty for direct requirement/test-data oracle requests. "
        f"Workspace: {remote_workdir}. "
        f"Output schema: {schema_blob}. "
        f"Input: {payload_blob}"
    )


def _normalize_test_oracle(item: dict[str, Any], index: int) -> dict[str, Any]:
    test_case_id = str(item.get("test_case_id") or item.get("test_id") or "").strip()
    oracle_id = str(item.get("id") or item.get("oracle_id") or f"ORACLE-{test_case_id or index}").strip() or f"ORACLE-{test_case_id or index}"
    return {
        "id": oracle_id,
        "test_case_id": test_case_id,
        "requirement_id": str(item.get("requirement_id") or item.get("req_id") or "").strip(),
        "coverage_item_id": _normalize_id_list(item.get("coverage_item_id") or item.get("coverage_item_ids")),
        "test_data": _normalize_text_array(item.get("test_data")),
        "expected_result": str(item.get("expected_result") or item.get("expected") or "").strip(),
        "oracle_basis": str(item.get("oracle_basis") or item.get("basis") or item.get("rationale") or "").strip(),
        "confidence": _normalize_confidence(item.get("confidence")),
        "review_required": _normalize_bool(item.get("review_required")),
    }


def _normalize_text_array(value: Any) -> list[str]:
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    text = str(value or "").strip()
    if not text:
        return []
    return [part.strip() for part in text.split("|") if part.strip()]


def _normalize_id_list(value: Any) -> str:
    if isinstance(value, list):
        return "; ".join(str(item).strip() for item in value if str(item).strip())
    return str(value or "").strip()


def _normalize_priority(value: Any) -> str:
    text = str(value or "").strip().lower()
    if text in {"high", "h", "高"}:
        return "High"
    if text in {"low", "l", "低"}:
        return "Low"
    return "Medium"


def _normalize_confidence(value: Any) -> str:
    text = str(value or "").strip().lower()
    if text == "high":
        return "High"
    if text == "low":
        return "Low"
    return "Medium"


def _normalize_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    return str(value or "").strip().lower() in {"true", "1", "yes", "y", "是"}


def _sort_key_for_test_oracle(item: dict[str, Any]) -> tuple[str, str]:
    return (str(item.get("requirement_id", "")), str(item.get("test_case_id", "")))
