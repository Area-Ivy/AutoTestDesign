from autotestdesign.detailed_test_generation import (
    DETAILED_TEST_SKILL,
    generate_detailed_test_cases_with_claude,
)
from autotestdesign.remote_claude import JSON_OUTPUT_END, JSON_OUTPUT_START, RemoteClaudeConfig


def test_detailed_multi_solution_falls_back_when_remote_bundle_is_incomplete(monkeypatch):
    coverage_items = [
        {"coverage_id": "CI-001", "coverage_label": "EP-001", "coverage_item": "Valid class"},
        {"coverage_id": "CI-002", "coverage_label": "BV-001", "coverage_item": "Minimum boundary"},
        {"coverage_id": "CI-003", "coverage_label": "DT-001", "coverage_item": "Decision rule"},
    ]
    coverage_mappings = [
        {"coverage_id": "CI-001", "test_case_ids": ["TC-BB-001"]},
        {"coverage_id": "CI-002", "test_case_ids": ["TC-BB-002"]},
        {"coverage_id": "CI-003", "test_case_ids": ["TC-BB-003"]},
    ]
    black_box_cases = [
        {"case_id": "TC-BB-001", "expected_result": "Accepted."},
        {"case_id": "TC-BB-002", "expected_result": "Boundary accepted."},
        {"case_id": "TC-BB-003", "expected_result": "Rule accepted."},
    ]
    bad_remote_payload = (
        f"{JSON_OUTPUT_START}\n"
        '{"selected_solution":"solution4",'
        '"detailed_test_cases":[{"test_case_id":"DTC-BAD-001","title":"Bad",'
        '"source_black_box_case_ids":["TC-BB-001"],"covered_coverage_items":["CI-001"],'
        '"preconditions":[],"steps":[],"test_data":{},"expected_result":"Bad","isolation_strategy":"Bad","priority":"High"}],'
        '"all_solutions":{"solution1":{"mode":"solution1","name":"Atomic Coverage Isolation","test_cases":[]}},'
        '"solution_summary":[{"mode":"solution4","test_case_count":999,"coverage_item_count":999}]}'
        f"\n{JSON_OUTPUT_END}"
    )

    monkeypatch.setattr("autotestdesign.detailed_test_generation.ensure_remote_skills", lambda config, skills: [{"skill_id": DETAILED_TEST_SKILL}])
    monkeypatch.setattr("autotestdesign.detailed_test_generation.run_remote_prompt", lambda prompt, config, skills: bad_remote_payload)

    result = generate_detailed_test_cases_with_claude(
        black_box_test_cases=black_box_cases,
        coverage_items=coverage_items,
        coverage_mappings=coverage_mappings,
        mode="solution4",
        include_all_solutions=True,
        config=RemoteClaudeConfig(enabled=True, host="host", user="root", password="pw", model="m"),
    )

    assert set(result["all_solutions"]) == {"solution1", "solution2", "solution3", "solution4"}
    assert result["detailed_test_cases"] == result["all_solutions"]["solution4"]["test_cases"]
    assert all(row["coverage_item_count"] == 3 for row in result["solution_summary"])
    assert all(row["coverage_rate"] == 100.0 for row in result["solution_summary"])
    assert result["solution_summary"][3]["test_case_count"] == len(result["all_solutions"]["solution4"]["test_cases"])


def test_detailed_single_solution_rejects_incomplete_remote_coverage(monkeypatch):
    response = (
        f"{JSON_OUTPUT_START}\n"
        '{"selected_solution":"solution2","detailed_test_cases":[{"test_case_id":"DTC-001","title":"Incomplete",'
        '"source_black_box_case_ids":["TC-BB-001"],"covered_coverage_items":["CI-001"],'
        '"preconditions":[],"steps":[],"test_data":{},"expected_result":"Only one item","isolation_strategy":"Optimized","priority":"High"}]}'
        f"\n{JSON_OUTPUT_END}"
    )

    monkeypatch.setattr("autotestdesign.detailed_test_generation.ensure_remote_skills", lambda config, skills: [{"skill_id": DETAILED_TEST_SKILL}])
    monkeypatch.setattr("autotestdesign.detailed_test_generation.run_remote_prompt", lambda prompt, config, skills: response)

    try:
        generate_detailed_test_cases_with_claude(
            black_box_test_cases=[{"case_id": "TC-BB-001"}, {"case_id": "TC-BB-002"}],
            coverage_items=[{"coverage_id": "CI-001"}, {"coverage_id": "CI-002"}],
            coverage_mappings=[
                {"coverage_id": "CI-001", "test_case_ids": ["TC-BB-001"]},
                {"coverage_id": "CI-002", "test_case_ids": ["TC-BB-002"]},
            ],
            mode="solution2",
            include_all_solutions=False,
            config=RemoteClaudeConfig(enabled=True, host="host", user="root", password="pw", model="m"),
        )
    except ValueError as error:
        assert "solution2 must preserve coverage IDs" in str(error)
    else:
        raise AssertionError("incomplete selected detailed solution must be rejected")
