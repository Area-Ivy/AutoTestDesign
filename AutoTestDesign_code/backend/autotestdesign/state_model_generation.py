from __future__ import annotations

import json
from dataclasses import replace
from typing import Any

from .remote_claude import RemoteClaudeConfig, ensure_remote_skills, extract_json_payload, run_remote_prompt


STATE_MODEL_SKILL = "white-box-state-modeling"
ALLOWED_COVERAGE_CRITERIA = {
    "All-State Coverage",
    "All-Transition Coverage",
    "All-Path Coverage",
    "Main-Path Coverage",
    "Risk-Path Coverage",
    "Shortest-Sequence Coverage",
}


def generate_state_models_with_claude(
    structured_requirements: list[dict[str, Any]],
    config: RemoteClaudeConfig,
    coverage_criterion: str = "All-State Coverage",
    remote_workdir: str | None = None,
) -> dict[str, Any]:
    if not structured_requirements:
        raise ValueError("没有可用于状态建模的结构化需求。")
    if not str(remote_workdir or "").strip():
        raise ValueError("请先指定 Claude Code 的项目工作区。")
    if not config.is_configured():
        raise RuntimeError("Remote Claude Code is not fully configured.")

    normalized_requirements = [
        _normalize_structured_requirement_input(item, index)
        for index, item in enumerate(structured_requirements, start=1)
        if isinstance(item, dict)
    ]
    if not normalized_requirements:
        raise ValueError("结构化需求为空，无法进行状态建模。")

    runtime_config = replace(config, remote_workdir=remote_workdir)
    deployed_skills = ensure_remote_skills(runtime_config, [STATE_MODEL_SKILL])
    prompt = _build_state_model_prompt(
        structured_requirements=normalized_requirements,
        coverage_criterion=_normalize_coverage_criterion(coverage_criterion),
        remote_workdir=remote_workdir,
    )
    response = run_remote_prompt(prompt, runtime_config, [STATE_MODEL_SKILL])
    payload = extract_json_payload(response)
    if any(key in payload for key in ("state_table", "state_transition_table", "all_state_optimal_sequence_table", "white_box_test_case_table")):
        return {
            "state_table": _normalize_state_table(payload.get("state_table", [])),
            "state_transition_table": _normalize_state_transition_table(payload.get("state_transition_table", [])),
            "all_state_optimal_sequence_table": _normalize_sequence_table(payload.get("all_state_optimal_sequence_table", []), coverage_criterion),
            "white_box_test_case_table": _normalize_white_box_test_case_table(payload.get("white_box_test_case_table", [])),
            "state_test_models": [],
            "deployed_skills": deployed_skills,
            "_raw_response": response,
        }
    items = payload.get("state_test_models", [])
    if not isinstance(items, list):
        raise ValueError("远端状态建模结果格式无效：state_test_models 必须是数组。")

    state_test_models = [
        _normalize_state_test_model(item, index, coverage_criterion)
        for index, item in enumerate(items, start=1)
        if isinstance(item, dict)
    ]
    state_test_models.sort(key=_sort_key_for_state_model)
    return {
        "state_test_models": state_test_models,
        "deployed_skills": deployed_skills,
        "_raw_response": response,
    }


def _normalize_structured_requirement_input(item: dict[str, Any], index: int) -> dict[str, Any]:
    requirement_id = str(item.get("requirement_id") or item.get("id") or f"REQ-{index:03d}").strip() or f"REQ-{index:03d}"
    return {
        "id": requirement_id,
        "requirement_description": str(item.get("requirement") or item.get("requirement_description", "")).strip(),
        "conditions": _normalize_text_array(item.get("conditions")),
        "expected_actions": _normalize_text_array(item.get("expected_action") or item.get("expected_actions")),
        "test_priority": _normalize_priority(item.get("test_priority")),
    }


def _build_state_model_prompt(
    structured_requirements: list[dict[str, Any]],
    coverage_criterion: str,
    remote_workdir: str,
) -> str:
    payload_blob = json.dumps(
        {
            "structured_requirements": structured_requirements,
            "coverage_criterion": coverage_criterion,
            "remote_workdir": remote_workdir,
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )
    schema_blob = json.dumps(
        {
            "state_table": [
                {
                    "state_id": "S0",
                    "state_name": "Anonymous",
                    "meaning": "The user is not logged in and accesses protected Q&A functionality.",
                    "observable_evidence": "Django client is not logged in.",
                }
            ],
            "state_transition_table": [
                {
                    "transition_id": "TR-01",
                    "from_state": "S0 Anonymous",
                    "event_guard": "Anonymous user accesses Q&A page",
                    "to_state": "S8 Rejected",
                    "expected_action": "Redirect to login; no Q&A data mutation",
                }
            ],
            "all_state_optimal_sequence_table": [
                {
                    "sequence_id": "WB-SEQ-AS-01",
                    "coverage_criterion": coverage_criterion,
                    "ordered_test_case_sequence": "TC-QA-001 -> TC-QA-003",
                    "corresponding_state_path": "S0 -> S8 -> S1",
                    "covered_states": "S0, S1, S8",
                    "why_optimal": "Visits each modeled state with minimal repeated setup.",
                }
            ],
            "white_box_test_case_table": [
                {
                    "test_case_id": "TC-QA-001",
                    "purpose": "Verify anonymous Q&A access is rejected",
                    "precondition": "User is not logged in",
                    "operation_input": "GET Q&A list page",
                    "expected_state_assertion": "S0 -> S8; response redirects to login; no Q&A data mutation",
                }
            ],
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )
    return (
        "Apply the white-box-state-modeling skill. "
        f"Workspace: {json.dumps(remote_workdir, ensure_ascii=False)}. "
        "Return exactly one JSON object wrapped by the AutoTestDesign JSON markers from the system wrapper; "
        "do not output summaries, markdown tables, or explanatory bullets. "
        "Read and follow the skill's SKILL.md as your binding specification — "
        "it defines state extraction rules, transition modelling rules, layering rules, "
        "sequence_type assignment, traceability integrity, coverage criteria, and quality gates. "
        "Use structured_requirements and implementation code in the workspace as the authoritative inputs. "
        "Produce exactly four document tables: state_table, state_transition_table, all_state_optimal_sequence_table, and white_box_test_case_table. "
        "Use the selected coverage criterion in the sequence table. "
        f"Output schema: {schema_blob}. "
        f"Input: {payload_blob}"
    )


def _normalize_state_table(rows: Any) -> list[dict[str, str]]:
    return [
        {
            "state_id": str(item.get("state_id") or item.get("id") or f"S{index - 1}").strip(),
            "state_name": str(item.get("state_name") or item.get("name") or "").strip(),
            "meaning": str(item.get("meaning") or item.get("description") or "").strip(),
            "observable_evidence": str(item.get("observable_evidence") or item.get("evidence") or "").strip(),
        }
        for index, item in enumerate(rows if isinstance(rows, list) else [], start=1)
        if isinstance(item, dict)
    ]


def _normalize_state_transition_table(rows: Any) -> list[dict[str, str]]:
    return [
        {
            "transition_id": str(item.get("transition_id") or item.get("id") or f"TR-{index:02d}").strip(),
            "from_state": str(item.get("from_state") or "").strip(),
            "event_guard": str(item.get("event_guard") or item.get("event") or item.get("condition") or "").strip(),
            "to_state": str(item.get("to_state") or "").strip(),
            "expected_action": str(item.get("expected_action") or "").strip(),
        }
        for index, item in enumerate(rows if isinstance(rows, list) else [], start=1)
        if isinstance(item, dict)
    ]


def _normalize_sequence_table(rows: Any, fallback_criterion: str) -> list[dict[str, str]]:
    criterion = _normalize_coverage_criterion(fallback_criterion)
    return [
        {
            "sequence_id": str(item.get("sequence_id") or item.get("id") or f"WB-SEQ-{index:02d}").strip(),
            "coverage_criterion": str(item.get("coverage_criterion") or criterion).strip(),
            "ordered_test_case_sequence": str(item.get("ordered_test_case_sequence") or item.get("sequence_steps") or "").strip(),
            "corresponding_state_path": str(item.get("corresponding_state_path") or "").strip(),
            "covered_states": str(item.get("covered_states") or "").strip(),
            "why_optimal": str(item.get("why_optimal") or item.get("optimization_rationale") or "").strip(),
        }
        for index, item in enumerate(rows if isinstance(rows, list) else [], start=1)
        if isinstance(item, dict)
    ]


def _normalize_white_box_test_case_table(rows: Any) -> list[dict[str, str]]:
    return [
        {
            "test_case_id": str(item.get("test_case_id") or item.get("id") or f"TC-WB-{index:03d}").strip(),
            "purpose": str(item.get("purpose") or item.get("title") or "").strip(),
            "precondition": str(item.get("precondition") or item.get("preconditions") or "").strip(),
            "operation_input": str(item.get("operation_input") or item.get("test_steps") or item.get("test_data") or "").strip(),
            "expected_state_assertion": str(item.get("expected_state_assertion") or item.get("expected_result") or "").strip(),
        }
        for index, item in enumerate(rows if isinstance(rows, list) else [], start=1)
        if isinstance(item, dict)
    ]


def _normalize_state_test_model(item: dict[str, Any], index: int, fallback_criterion: str) -> dict[str, Any]:
    requirement_id = str(item.get("requirement_id", "")).strip()
    model_id = str(item.get("id") or f"SM-{requirement_id or 'REQ'}-{index:03d}").strip() or f"SM-{requirement_id or 'REQ'}-{index:03d}"
    related_coverage_items = _normalize_text_array(item.get("related_coverage_items"))
    coverage_targets = _normalize_text_array(item.get("coverage_targets"))
    states = _normalize_text_array(item.get("states"))
    state_definitions = _normalize_state_definitions(item.get("state_definitions"), states)
    if not states:
        states = [state["name"] for state in state_definitions if state.get("name")]
    transitions = [
        _normalize_transition(transition, transition_index, model_id)
        for transition_index, transition in enumerate(item.get("transitions", []), start=1)
        if isinstance(transition, dict)
    ]
    sequences = [
        _normalize_sequence(sequence, sequence_index, model_id)
        for sequence_index, sequence in enumerate(item.get("generated_sequences", []), start=1)
        if isinstance(sequence, dict)
    ]
    generated_test_cases = [
        _normalize_generated_test_case(test_case, test_case_index, model_id, requirement_id)
        for test_case_index, test_case in enumerate(item.get("generated_test_cases", []), start=1)
        if isinstance(test_case, dict)
    ]
    if not generated_test_cases:
        generated_test_cases = [
            _build_test_case_from_sequence(sequence, sequence_index, model_id, requirement_id)
            for sequence_index, sequence in enumerate(sequences, start=1)
        ]
    traceability = [
        _normalize_traceability_row(row)
        for row in item.get("traceability", [])
        if isinstance(row, dict)
    ]
    if not traceability:
        traceability = _build_traceability_from_sequences(
            generated_test_cases,
            sequences,
            requirement_id,
            coverage_targets or related_coverage_items,
        )
    return {
        "id": model_id,
        "requirement_id": requirement_id,
        "related_coverage_items": related_coverage_items,
        "coverage_targets": coverage_targets,
        "model_kind": str(item.get("model_kind") or "state_transition_model").strip() or "state_transition_model",
        "model_scope": str(item.get("model_scope", "")).strip(),
        "modeling_layer": str(item.get("modeling_layer", "")).strip(),
        "model_boundary": str(item.get("model_boundary", "")).strip(),
        "states": states,
        "state_definitions": state_definitions,
        "initial_state": str(item.get("initial_state", "")).strip(),
        "final_states": _normalize_text_array(item.get("final_states")),
        "state_descriptions": _normalize_dict_field(item.get("state_descriptions")),
        "entry_exit_actions": _normalize_dict_field(item.get("entry_exit_actions")),
        "assumptions": _normalize_text_array(item.get("assumptions")),
        "model_type": _normalize_model_type(item.get("model_type")),
        "derived_from_code": _normalize_bool(item.get("derived_from_code")),
        "source_inputs": _normalize_source_inputs(item.get("source_inputs")),
        "transitions": transitions,
        "coverage_criterion": _normalize_coverage_criterion_value(item.get("coverage_criterion") or fallback_criterion),
        "coverage_goal": _normalize_coverage_goal(item.get("coverage_criterion"), fallback_criterion),
        "generated_sequences": sequences,
        "generated_test_cases": generated_test_cases,
        "coverage_report": _normalize_coverage_report(
            item.get("coverage_report"),
            states=states,
            transitions=transitions,
            sequences=sequences,
        ),
        "traceability": traceability,
        "code_derived_coverage_items": [
            _normalize_code_derived_coverage_item(ci, ci_index)
            for ci_index, ci in enumerate(item.get("code_derived_coverage_items", []), start=1)
            if isinstance(ci, dict)
        ],
    }


def _normalize_transition(item: dict[str, Any], index: int, model_id: str) -> dict[str, Any]:
    transition_id = str(item.get("id") or f"TR-{model_id}-{index:02d}").strip() or f"TR-{model_id}-{index:02d}"
    return {
        "id": transition_id,
        "from_state": str(item.get("from_state", "")).strip(),
        "event": str(item.get("event", "")).strip(),
        "condition": str(item.get("condition", "")).strip(),
        "guard_expression": str(item.get("guard_expression") or item.get("condition", "")).strip(),
        "to_state": str(item.get("to_state", "")).strip(),
        "outcome": str(item.get("outcome", "")).strip(),
        "expected_action": str(item.get("expected_action", "")).strip(),
        "transition_type": _normalize_transition_type(item.get("transition_type")),
        "priority": _normalize_priority(item.get("priority")),
        "source": _normalize_source(item.get("source")),
        "trace_status": _normalize_trace_status(item.get("trace_status")),
        "linked_requirement_ids": _normalize_text_array(item.get("linked_requirement_ids")),
        "linked_coverage_target_ids": _normalize_text_array(
            item.get("linked_coverage_target_ids") or item.get("linked_coverage_item_ids")
        ),
    }


def _normalize_sequence(item: dict[str, Any], index: int, model_id: str) -> dict[str, Any]:
    sequence_id = str(item.get("id") or f"SEQ-{model_id}-{index:02d}").strip() or f"SEQ-{model_id}-{index:02d}"
    return {
        "id": sequence_id,
        "covered_states": _normalize_text_array(item.get("covered_states")),
        "covered_transitions": _normalize_text_array(item.get("covered_transitions")),
        "sequence_steps": _normalize_text_array(item.get("sequence_steps")),
        "expected_result": str(item.get("expected_result", "")).strip(),
        "test_priority": _normalize_priority(item.get("test_priority")),
        "test_data": _normalize_text_array(item.get("test_data")),
        "sequence_type": _normalize_sequence_type(item.get("sequence_type")),
        "optimization_rationale": str(item.get("optimization_rationale", "")).strip(),
    }


def _normalize_generated_test_case(item: dict[str, Any], index: int, model_id: str, requirement_id: str) -> dict[str, Any]:
    test_case_id = str(item.get("id") or item.get("test_case_id") or f"TC-WB-{model_id}-{index:02d}").strip()
    return {
        "id": test_case_id or f"TC-WB-{model_id}-{index:02d}",
        "source_sequence_id": str(item.get("source_sequence_id", "")).strip(),
        "requirement_id": str(item.get("requirement_id") or requirement_id).strip(),
        "title": str(item.get("title", "")).strip(),
        "preconditions": _normalize_text_array(item.get("preconditions")),
        "test_steps": _normalize_text_array(item.get("test_steps")),
        "test_data": _normalize_text_array(item.get("test_data")),
        "expected_result": str(item.get("expected_result", "")).strip(),
        "test_priority": _normalize_priority(item.get("test_priority")),
    }


def _build_test_case_from_sequence(sequence: dict[str, Any], index: int, model_id: str, requirement_id: str) -> dict[str, Any]:
    sequence_id = str(sequence.get("id", "")).strip()
    return {
        "id": f"TC-WB-{model_id}-{index:02d}",
        "source_sequence_id": sequence_id,
        "requirement_id": requirement_id,
        "title": f"Execute state sequence {sequence_id or index}",
        "preconditions": [],
        "test_steps": sequence.get("sequence_steps", []),
        "test_data": sequence.get("test_data", []),
        "expected_result": str(sequence.get("expected_result", "")).strip(),
        "test_priority": _normalize_priority(sequence.get("test_priority")),
    }


def _normalize_text_array(value: Any) -> list[str]:
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    text = str(value or "").strip()
    if not text:
        return []
    return [part.strip() for part in text.split("|") if part.strip()]


def _normalize_state_definitions(value: Any, state_names: list[str]) -> list[dict[str, str]]:
    if isinstance(value, list):
        rows = []
        for index, item in enumerate(value, start=1):
            if isinstance(item, dict):
                name = str(item.get("name") or item.get("state_name") or "").strip()
                if not name:
                    continue
                rows.append(
                    {
                        "id": str(item.get("id") or item.get("state_id") or f"S{index - 1}").strip(),
                        "name": name,
                        "description": str(item.get("description", "")).strip(),
                        "state_type": str(item.get("state_type", "")).strip(),
                        "invariant": str(item.get("invariant", "")).strip(),
                        "evidence": str(item.get("evidence", "")).strip(),
                    }
                )
            else:
                name = str(item or "").strip()
                if name:
                    rows.append(
                        {
                            "id": f"S{index - 1}",
                            "name": name,
                            "description": "",
                            "state_type": "",
                            "invariant": "",
                            "evidence": "",
                        }
                    )
        if rows:
            known_names = {row["name"] for row in rows}
            for index, state_name in enumerate(state_names):
                if state_name and state_name not in known_names:
                    rows.append(
                        {
                            "id": f"S{index}",
                            "name": state_name,
                            "description": "",
                            "state_type": "",
                            "invariant": "",
                            "evidence": "",
                        }
                    )
            return rows
    return [
        {
            "id": f"S{index}",
            "name": state_name,
            "description": "",
            "state_type": "",
            "invariant": "",
            "evidence": "",
        }
        for index, state_name in enumerate(state_names)
    ]


def _normalize_priority(value: Any) -> str:
    text = str(value or "").strip().lower()
    if text in {"high", "h", "高"}:
        return "High"
    if text in {"low", "l", "低"}:
        return "Low"
    return "Medium"


def _normalize_coverage_criterion(value: Any) -> str:
    text = str(value or "").strip()
    if text in ALLOWED_COVERAGE_CRITERIA:
        return text
    lower_text = text.lower()
    if "risk" in lower_text or "风险" in lower_text:
        return "Risk-Path Coverage"
    if "shortest" in lower_text or "最短" in lower_text or "最优" in lower_text:
        return "Shortest-Sequence Coverage"
    if "transition" in lower_text or "转换" in lower_text:
        return "All-Transition Coverage"
    if "all-path" in lower_text or "all path" in lower_text or "全路径" in lower_text:
        return "All-Path Coverage"
    if "path" in lower_text or "路径" in lower_text:
        return "Main-Path Coverage"
    return "All-State Coverage"


def _normalize_coverage_criterion_value(value: Any) -> str:
    if isinstance(value, dict):
        return _normalize_coverage_criterion(value.get("type") or value.get("name"))
    return _normalize_coverage_criterion(value)


def _normalize_coverage_goal(value: Any, fallback_criterion: str) -> dict[str, Any]:
    if isinstance(value, dict):
        return {
            "type": _normalize_coverage_criterion(value.get("type") or fallback_criterion),
            "description": str(value.get("description", "")).strip(),
            "target_states": _normalize_text_array(value.get("target_states")),
            "target_transitions": _normalize_text_array(value.get("target_transitions")),
        }
    return {
        "type": _normalize_coverage_criterion(value or fallback_criterion),
        "description": "",
        "target_states": [],
        "target_transitions": [],
    }


def _normalize_coverage_report(
    value: Any,
    states: list[str] | None = None,
    transitions: list[dict[str, str]] | None = None,
    sequences: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    states = states or []
    transition_ids = [transition.get("id", "") for transition in transitions or [] if transition.get("id")]
    covered_states = _unique_strings([state for sequence in sequences or [] for state in sequence.get("covered_states", [])])
    covered_transitions = _unique_strings([transition for sequence in sequences or [] for transition in sequence.get("covered_transitions", [])])
    if not isinstance(value, dict):
        state_rate = _coverage_rate(len(covered_states), len(states))
        transition_rate = _coverage_rate(len(covered_transitions), len(transition_ids))
        return {
            "state_coverage": state_rate,
            "transition_coverage": transition_rate,
            "covered_states": covered_states,
            "covered_transitions": covered_transitions,
            "uncovered_states": [state for state in states if state not in covered_states],
            "uncovered_transitions": [transition_id for transition_id in transition_ids if transition_id not in covered_transitions],
            "uncovered_reasons": [],
        }
    return {
        "state_coverage": str(value.get("state_coverage", "")).strip() or _coverage_rate(len(_normalize_text_array(value.get("covered_states")) or covered_states), len(states)),
        "transition_coverage": str(value.get("transition_coverage", "")).strip() or _coverage_rate(len(_normalize_text_array(value.get("covered_transitions")) or covered_transitions), len(transition_ids)),
        "covered_states": _normalize_text_array(value.get("covered_states")) or covered_states,
        "covered_transitions": _normalize_text_array(value.get("covered_transitions")) or covered_transitions,
        "uncovered_states": _normalize_text_array(value.get("uncovered_states")),
        "uncovered_transitions": _normalize_text_array(value.get("uncovered_transitions")),
        "uncovered_reasons": _normalize_text_array(value.get("uncovered_reasons")),
    }


def _normalize_traceability_row(value: dict[str, Any]) -> dict[str, Any]:
    return {
        "test_case_id": str(value.get("test_case_id", "")).strip(),
        "sequence_id": str(value.get("sequence_id", "")).strip(),
        "states": _normalize_text_array(value.get("states")),
        "transitions": _normalize_text_array(value.get("transitions")),
        "requirement_ids": _normalize_text_array(value.get("requirement_ids") or value.get("requirements")),
        "coverage_target_ids": _normalize_text_array(
            value.get("coverage_target_ids") or value.get("coverage_item_ids") or value.get("related_coverage_items")
        ),
    }


def _build_traceability_from_sequences(
    test_cases: list[dict[str, Any]],
    sequences: list[dict[str, Any]],
    requirement_id: str,
    coverage_target_ids: list[str],
) -> list[dict[str, Any]]:
    sequence_by_id = {sequence.get("id"): sequence for sequence in sequences}
    rows = []
    for test_case in test_cases:
        sequence_id = test_case.get("source_sequence_id", "")
        sequence = sequence_by_id.get(sequence_id, {})
        rows.append(
            {
                "test_case_id": test_case.get("id", ""),
                "sequence_id": sequence_id,
                "states": sequence.get("covered_states", []),
                "transitions": sequence.get("covered_transitions", []),
                "requirement_ids": [requirement_id] if requirement_id else [],
                "coverage_target_ids": coverage_target_ids,
            }
        )
    return rows


def _coverage_rate(covered_count: int, total_count: int) -> str:
    if total_count <= 0:
        return ""
    return f"{(covered_count / total_count) * 100:.1f}%"


def _unique_strings(values: list[str]) -> list[str]:
    result = []
    seen = set()
    for value in values:
        text = str(value or "").strip()
        if text and text not in seen:
            seen.add(text)
            result.append(text)
    return result


def _normalize_source_inputs(value: Any) -> dict[str, list[str]]:
    if not isinstance(value, dict):
        return {"requirements": [], "code_files": []}
    return {
        "requirements": _normalize_text_array(value.get("requirements")),
        "code_files": _normalize_text_array(value.get("code_files")),
    }


def _sort_key_for_state_model(item: dict[str, Any]) -> tuple[str, str]:
    return (str(item.get("requirement_id", "")), str(item.get("id", "")))


def _normalize_transition_type(value: Any) -> str:
    text = str(value or "").strip().lower()
    if text in {"exception", "error", "异常", "错误"}:
        return "exception"
    if text in {"timeout", "超时"}:
        return "timeout"
    return "normal"


def _normalize_sequence_type(value: Any) -> str:
    text = str(value or "").strip().lower()
    if text in {"all-transition", "all transition", "全转换"}:
        return "all-transition"
    if text in {"switch", "switch-cover", "状态切换"}:
        return "switch-cover"
    if text in {"path", "路径"}:
        return "path"
    return "happy-path"


def _normalize_model_type(value: Any) -> str:
    text = str(value or "").strip().lower()
    if text in {"moore", "摩尔"}:
        return "Moore"
    return "Mealy"


def _normalize_dict_field(value: Any) -> dict[str, Any]:
    if isinstance(value, dict):
        return {str(k).strip(): v for k, v in value.items() if str(k).strip()}
    return {}


def _normalize_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    return str(value or "").strip().lower() in {"true", "1", "yes", "y", "是"}


def _normalize_source(value: Any) -> dict[str, str]:
    """Normalize the source evidence for a transition."""
    if isinstance(value, dict):
        return {
            "type": str(value.get("type", "")).strip(),
            "file": str(value.get("file", "")).strip(),
            "method": str(value.get("method", "")).strip(),
            "line_range": str(value.get("line_range", "")).strip(),
        }
    return {"type": "", "file": "", "method": "", "line_range": ""}


def _normalize_trace_status(value: Any) -> str:
    """Normalize trace_status: traced, code_only, requirement_only, conflict."""
    text = str(value or "").strip().lower()
    if text in {"code_only", "code-only", "code derived", "code", "代码", "仅代码"}:
        return "code_only"
    if text in {"requirement_only", "requirement-only", "req_only", "仅需求"}:
        return "requirement_only"
    if text in {"conflict", "冲突", "不一致"}:
        return "conflict"
    if text in {"traced", "已追溯", "正常"}:
        return "traced"
    return "traced"


def _normalize_code_derived_coverage_item(item: dict[str, Any], index: int) -> dict[str, Any]:
    """Normalize a code-derived coverage item for behaviors not traced to requirements."""
    return {
        "id": str(item.get("id") or f"CI-CODE-{index:03d}").strip() or f"CI-CODE-{index:03d}",
        "source": str(item.get("source") or "source_code").strip() or "source_code",
        "requirement_id": str(item.get("requirement_id") or "").strip(),
        "trace_status": _normalize_trace_status(item.get("trace_status")) or "code_only",
        "title": str(item.get("title", "")).strip(),
        "coverage_dimension": str(item.get("coverage_dimension", "")).strip(),
        "test_priority": _normalize_priority(item.get("test_priority")),
        "evidence": {
            "file": str((item.get("evidence") or {}).get("file", "")).strip(),
            "method": str((item.get("evidence") or {}).get("method", "")).strip(),
            "condition": str((item.get("evidence") or {}).get("condition", "")).strip(),
            "line_range": str((item.get("evidence") or {}).get("line_range", "")).strip(),
        },
        "suggested_action": str(item.get("suggested_action", "")).strip(),
    }
