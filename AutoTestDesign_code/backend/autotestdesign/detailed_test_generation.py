from __future__ import annotations

import json
from dataclasses import replace
from typing import Any

from .regeneration import append_regeneration_instructions
from .workflow_service import build_detailed_solution_bundle
from .remote_claude import (
    JSON_OUTPUT_END,
    JSON_OUTPUT_START,
    RemoteClaudeConfig,
    ensure_remote_skills,
    extract_json_payload,
    run_remote_prompt,
)


DETAILED_TEST_SKILL = "detailed-test-generation"


def generate_detailed_test_cases_with_claude(
    *,
    black_box_test_cases: list[dict[str, Any]],
    coverage_items: list[dict[str, Any]],
    coverage_mappings: list[dict[str, Any]] | None = None,
    mode: str = "solution1",
    include_all_solutions: bool = False,
    config: RemoteClaudeConfig,
    remote_workdir: str | None = None,
    regeneration_context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if not black_box_test_cases:
        raise ValueError("Please provide black-box test cases first.")
    if not coverage_items:
        raise ValueError("Please provide coverage items first.")
    if not config.is_configured():
        raise RuntimeError("Remote Claude Code is not fully configured.")

    runtime_config = replace(config, remote_workdir=(remote_workdir or config.remote_workdir))
    deployed_skills = ensure_remote_skills(runtime_config, [DETAILED_TEST_SKILL])
    prompt = _build_detailed_test_prompt(
        black_box_test_cases=black_box_test_cases,
        coverage_items=coverage_items,
        coverage_mappings=coverage_mappings or [],
        mode=mode,
        include_all_solutions=include_all_solutions,
        regeneration_context=regeneration_context,
    )
    response = run_remote_prompt(prompt, runtime_config, [DETAILED_TEST_SKILL])
    payload = extract_json_payload(response)
    rows = payload.get("detailed_test_cases", [])
    if not isinstance(rows, list):
        raise ValueError("Invalid remote detailed-test result: detailed_test_cases must be an array.")

    detailed_test_cases = [
        _normalize_detailed_test_case(row, index)
        for index, row in enumerate(rows, start=1)
        if isinstance(row, dict)
    ]
    selected_solution = _normalize_solution_mode(mode)
    result: dict[str, Any] = {
        "selected_solution": selected_solution,
        "detailed_test_cases": detailed_test_cases,
        "deployed_skills": deployed_skills,
        "_raw_response": response,
    }
    if include_all_solutions:
        all_solutions = _normalize_remote_all_solutions(payload.get("all_solutions"))
        if not _all_solutions_are_valid(all_solutions, coverage_items, coverage_mappings or []):
            local_bundle = build_detailed_solution_bundle(
                black_box_test_cases,
                coverage_items,
                coverage_mappings=coverage_mappings or [],
                selected_mode=selected_solution,
            )
            all_solutions = local_bundle["all_solutions"]
            solution_summary = local_bundle["solution_summary"]
            detailed_test_cases = local_bundle["detailed_test_cases"]
        else:
            all_solutions, solution_summary = _finalize_solution_bundle(all_solutions, coverage_items)
            selected_payload = all_solutions.get(selected_solution, {})
            selected_cases = selected_payload.get("test_cases") if isinstance(selected_payload, dict) else None
            if isinstance(selected_cases, list):
                detailed_test_cases = selected_cases
        result.update(
            {
                "selected_solution": selected_solution,
                "detailed_test_cases": detailed_test_cases,
                "all_solutions": all_solutions,
                "solution_summary": solution_summary,
            }
        )
    elif not _solution_cases_are_valid(selected_solution, detailed_test_cases, coverage_items, coverage_mappings or []):
        raise ValueError(
            f"Invalid remote detailed-test result: {selected_solution} must preserve coverage IDs, mapped source case IDs, "
            "and the selected solution coverage rules."
        )
    return result


def _build_detailed_test_prompt(
    *,
    black_box_test_cases: list[dict[str, Any]],
    coverage_items: list[dict[str, Any]],
    coverage_mappings: list[dict[str, Any]],
    mode: str,
    include_all_solutions: bool = False,
    regeneration_context: dict[str, Any] | None = None,
) -> str:
    payload = json.dumps(
        {
            "mode": mode,
            "include_all_solutions": include_all_solutions,
            "black_box_test_cases": black_box_test_cases,
            "coverage_items": coverage_items,
            "coverage_mappings": coverage_mappings,
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )
    schema_object: dict[str, Any] = {
        "selected_solution": "solution4",
        "detailed_test_cases": [
            {
                "test_case_id": "DTC-QA-S4-001",
                "title": "Balanced Coverage Suite detailed test for EP-001 and BV-001",
                "source_black_box_case_ids": ["TC-BB-001"],
                "covered_coverage_items": ["CI-001", "CI-005"],
                "preconditions": ["User account exists"],
                "steps": ["Open the Q&A page", "Submit the specified request"],
                "test_data": {"request": "Concrete executable input"},
                "expected_result": "Observable expected outcome",
                "isolation_strategy": "Balanced Coverage Suite: grouped by requirement and compatible behavior.",
                "priority": "High",
            }
        ],
    }
    if include_all_solutions:
        schema_object["all_solutions"] = {
            "solution1": {"mode": "solution1", "name": "Atomic Coverage Isolation", "test_cases": []},
            "solution2": {"mode": "solution2", "name": "Optimized Coverage Suite", "test_cases": []},
            "solution3": {"mode": "solution3", "name": "Maximum Isolation Suite", "test_cases": []},
            "solution4": {"mode": "solution4", "name": "Balanced Coverage Suite", "test_cases": []},
        }
        schema_object["solution_summary"] = [
            {
                "mode": "solution4",
                "name": "Balanced Coverage Suite",
                "test_case_count": 1,
                "coverage_item_count": 2,
                "total_coverage_items": 2,
                "coverage_rate": 100.0,
                "average_coverage_density": 2.0,
                "isolation_level": "High",
            }
        ]
    schema = json.dumps(schema_object, ensure_ascii=False, separators=(",", ":"))
    prompt = (
        "Apply the detailed-test-generation skill. Generate executable detailed test cases from black-box cases, "
        "coverage items, and coverage mappings.\n"
        "Return the final answer in this exact stdout shape:\n"
        f"{JSON_OUTPUT_START}\n"
        "{...valid JSON object...}\n"
        f"{JSON_OUTPUT_END}\n"
        "Do not output markdown fences, comments, summaries, or text outside the markers.\n"
        "Supported modes are solution1, solution2, solution3, and solution4; aliases s1/s2/s3/s4, "
        "optimized, isolated, and balanced should resolve to those solution modes. "
        "For mode solution1, return exactly one detailed test case for each atomic coverage item. "
        "For solution3, also return one case per atomic coverage item and explicitly identify the Maximum Isolation Suite strategy. "
        "For solution2 and solution4, compatible items may be merged, but the union of covered_coverage_items must equal all coverage_items coverage IDs. "
        "When include_all_solutions is false, return only selected_solution and detailed_test_cases for the selected mode. "
        "When include_all_solutions is true, return selected_solution, detailed_test_cases for the selected mode, all_solutions for solution1..solution4, and solution_summary. "
        "Use coverage_mappings as the source for source_black_box_case_ids, and use coverage_items.coverage_id "
        "for covered_coverage_items. Do not require coverage IDs inside black_box_test_cases.\n"
        f"Output schema: {schema}.\n"
        f"Input JSON: {payload}"
    )
    return append_regeneration_instructions(prompt, regeneration_context)


def _normalize_detailed_test_case(row: dict[str, Any], index: int) -> dict[str, Any]:
    test_case_id = str(row.get("test_case_id") or row.get("id") or f"DTC-{index:03d}").strip() or f"DTC-{index:03d}"
    covered_items = _normalize_text_array(row.get("covered_coverage_items") or row.get("coverage_items"))
    source_case_ids = _normalize_text_array(row.get("source_black_box_case_ids") or row.get("source_test_case_ids"))
    priority = _normalize_priority(row.get("priority") or row.get("test_priority"))
    return {
        "test_case_id": test_case_id,
        "title": str(row.get("title") or "").strip(),
        "source_black_box_case_ids": source_case_ids,
        "covered_coverage_items": covered_items,
        "preconditions": _normalize_text_array(row.get("preconditions")),
        "steps": _normalize_text_array(row.get("steps") or row.get("test_steps")),
        "test_data": row.get("test_data", {}),
        "expected_result": str(row.get("expected_result") or row.get("expected") or "").strip(),
        "isolation_strategy": str(row.get("isolation_strategy") or "Atomic Coverage Isolation: one detailed test case is isolated for exactly one atomic coverage item.").strip(),
        "priority": priority,
        "id": test_case_id,
        "test_priority": priority,
    }


def _normalize_remote_all_solutions(value: Any) -> dict[str, dict[str, Any]]:
    if not isinstance(value, dict):
        return {}
    normalized: dict[str, dict[str, Any]] = {}
    for raw_mode, payload in value.items():
        mode = _normalize_solution_mode(raw_mode)
        if not isinstance(payload, dict):
            continue
        rows = payload.get("test_cases") or payload.get("detailed_test_cases") or []
        if not isinstance(rows, list):
            continue
        test_cases = [
            _normalize_detailed_test_case(row, index)
            for index, row in enumerate(rows, start=1)
            if isinstance(row, dict)
        ]
        normalized[mode] = {
            **payload,
            "mode": mode,
            "name": str(payload.get("name") or _solution_name(mode)).strip() or _solution_name(mode),
            "test_cases": test_cases,
        }
    return normalized


def _all_solutions_are_valid(
    all_solutions: dict[str, dict[str, Any]],
    coverage_items: list[dict[str, Any]],
    coverage_mappings: list[dict[str, Any]],
) -> bool:
    expected_modes = {"solution1", "solution2", "solution3", "solution4"}
    if set(all_solutions) != expected_modes:
        return False
    for mode in expected_modes:
        payload = all_solutions.get(mode)
        if not isinstance(payload, dict):
            return False
        if not _solution_cases_are_valid(mode, payload.get("test_cases", []), coverage_items, coverage_mappings):
            return False
    return True


def _solution_cases_are_valid(
    mode: str,
    test_cases: list[dict[str, Any]],
    coverage_items: list[dict[str, Any]],
    coverage_mappings: list[dict[str, Any]],
) -> bool:
    if not isinstance(test_cases, list) or not test_cases:
        return False
    coverage_ids = _coverage_ids_from_items(coverage_items)
    coverage_id_set = set(coverage_ids)
    if not coverage_id_set:
        return False

    covered_ids: set[str] = set()
    mapping_source_ids = _source_ids_by_coverage(coverage_mappings)
    enforce_mapping_sources = bool(mapping_source_ids)
    normalized_mode = _normalize_solution_mode(mode)

    if normalized_mode in {"solution1", "solution3"} and len(test_cases) != len(coverage_ids):
        return False

    for row in test_cases:
        if not isinstance(row, dict):
            return False
        row_coverage_ids = _normalize_text_array(row.get("covered_coverage_items") or row.get("coverage_item_id"))
        if not row_coverage_ids:
            return False
        if any(coverage_id not in coverage_id_set for coverage_id in row_coverage_ids):
            return False
        if normalized_mode in {"solution1", "solution3"} and len(row_coverage_ids) != 1:
            return False
        covered_ids.update(row_coverage_ids)

        if enforce_mapping_sources:
            source_ids = set(_normalize_text_array(row.get("source_black_box_case_ids") or row.get("source_test_case_ids")))
            allowed_source_ids = {
                source_id
                for coverage_id in row_coverage_ids
                for source_id in mapping_source_ids.get(coverage_id, [])
            }
            if not source_ids or not allowed_source_ids or not source_ids.issubset(allowed_source_ids):
                return False

    return covered_ids == coverage_id_set


def _finalize_solution_bundle(
    all_solutions: dict[str, dict[str, Any]],
    coverage_items: list[dict[str, Any]],
) -> tuple[dict[str, dict[str, Any]], list[dict[str, Any]]]:
    finalized: dict[str, dict[str, Any]] = {}
    summaries: list[dict[str, Any]] = []
    for mode in ("solution1", "solution2", "solution3", "solution4"):
        payload = all_solutions[mode]
        test_cases = payload.get("test_cases", [])
        summary = _solution_summary(mode, test_cases, coverage_items)
        finalized[mode] = {
            "mode": mode,
            "name": _solution_name(mode),
            "test_cases": test_cases,
            "summary": summary,
        }
        summaries.append(summary)
    return finalized, summaries


def _solution_summary(mode: str, test_cases: list[dict[str, Any]], coverage_items: list[dict[str, Any]]) -> dict[str, Any]:
    coverage_ids = set(_coverage_ids_from_items(coverage_items))
    covered_ids = {
        coverage_id
        for row in test_cases
        for coverage_id in _normalize_text_array(row.get("covered_coverage_items") or row.get("coverage_item_id"))
        if coverage_id in coverage_ids
    }
    total_coverage = len(coverage_ids)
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


def _coverage_ids_from_items(coverage_items: list[dict[str, Any]]) -> list[str]:
    ids: list[str] = []
    for index, item in enumerate(coverage_items, start=1):
        if not isinstance(item, dict):
            continue
        coverage_id = str(item.get("coverage_id") or item.get("id") or item.get("coverage_item_id") or f"CI-{index:03d}").strip()
        if coverage_id:
            ids.append(coverage_id)
    return ids


def _source_ids_by_coverage(coverage_mappings: list[dict[str, Any]]) -> dict[str, list[str]]:
    result: dict[str, list[str]] = {}
    for mapping in coverage_mappings:
        if not isinstance(mapping, dict):
            continue
        coverage_id = str(mapping.get("coverage_id") or mapping.get("id") or mapping.get("coverage_item_id") or "").strip()
        source_ids = _normalize_text_array(mapping.get("test_case_ids") or mapping.get("source_test_case_ids"))
        if coverage_id and source_ids:
            result[coverage_id] = source_ids
    return result


def _normalize_solution_mode(mode: Any) -> str:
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
        "s4": "solution4",
        "solution4": "solution4",
        "balanced": "solution4",
        "balance": "solution4",
    }
    return aliases.get(text, "solution1")


def _solution_name(mode: str) -> str:
    return {
        "solution1": "Atomic Coverage Isolation",
        "solution2": "Optimized Coverage Suite",
        "solution3": "Maximum Isolation Suite",
        "solution4": "Balanced Coverage Suite",
    }.get(mode, "Atomic Coverage Isolation")


def _solution_isolation_level(mode: str) -> str:
    return {
        "solution1": "Highest",
        "solution2": "Medium",
        "solution3": "Highest",
        "solution4": "High",
    }.get(mode, "Highest")


def _normalize_text_array(value: Any) -> list[str]:
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    text = str(value or "").strip()
    if not text:
        return []
    return [part.strip() for part in text.split("|") if part.strip()]


def _normalize_priority(value: Any) -> str:
    text = str(value or "").strip().lower()
    if text in {"high", "h"}:
        return "High"
    if text in {"low", "l"}:
        return "Low"
    return "Medium"
