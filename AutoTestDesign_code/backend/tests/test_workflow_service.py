from autotestdesign.workflow_service import (
    build_detailed_solution_bundle,
    build_evidence_package,
    build_traceability_rows,
    analyze_test_results,
    assemble_ieee829_document,
    generate_black_box_cases_from_requirements,
    generate_detailed_test_cases,
    generate_test_design_specification,
    generate_test_plan,
    identify_coverage_items_from_black_box_cases,
    identify_coverage_items,
    optimize_suite_rows,
    score_coverage_rows,
    score_requirement_rows,
    select_coverage_strategies,
)


STRUCTURED = [
    {
        "id": "QA-FR-04",
        "requirement_description": "When a user votes on a question, the vote value must be up or down and duplicate votes must update the existing vote.",
        "input_fields": "vote_value",
        "data_ranges": "up | down",
        "conditions": "when target exists | when user repeats a vote",
        "expected_actions": "update existing vote state | reject invalid vote value",
        "risk_id": "R-004",
        "risk_score": 86,
        "test_priority": "High",
    }
]


def test_standard_workflow_services_preserve_required_fields():
    requirement_risks = score_requirement_rows(STRUCTURED)
    coverage_items = identify_coverage_items(STRUCTURED)
    coverage_risks = score_coverage_rows(coverage_items)
    strategies = select_coverage_strategies(coverage_items)

    assert requirement_risks[0]["requirement_id"] == "QA-FR-04"
    assert coverage_items
    assert all(item["requirement_id"] == "QA-FR-04" for item in coverage_items)
    assert all(item["risk_id"] == "R-004" for item in coverage_items)
    assert all(row["coverage_item_id"] for row in coverage_risks)
    assert all(row["selected_methods"] for row in strategies)
    assert any("Decision Table Testing" in row["selected_methods"] for row in strategies)


def test_bootcamp_qa_defaults_use_requirement_level_module_risk_ids():
    rows = [
        {
            "id": "QA-FR-11",
            "requirement_description": "Accepting an answer marks the question as answered and only one answer as accepted.",
            "risk_score": 88,
            "test_priority": "High",
        }
    ]

    requirement_risks = score_requirement_rows(rows)
    coverage_items = identify_coverage_items(rows)
    coverage_risks = score_coverage_rows(coverage_items)

    assert requirement_risks[0]["risk_id"] == "QA-R-011"
    assert all(item["risk_id"] == "QA-R-011" for item in coverage_items)
    assert all(row["risk_id"] == "QA-R-011" for row in coverage_risks)


def test_suite_optimization_and_traceability_use_standard_schema():
    coverage_items = identify_coverage_items(STRUCTURED)
    coverage_items[0]["source_test_case_ids"] = ["TC-QA-001", "TC-QA-002"]
    black_box_cases = [
        {
            "id": "TC-QA-001",
            "requirement_id": "QA-FR-04",
            "risk_id": "R-004",
            "test_method": "Decision Table Testing",
            "title": "Repeated vote updates existing record",
            "expected_result": "The existing vote is updated and no duplicate vote row is created.",
            "test_priority": "High",
            "risk_score": 86,
        },
        {
            "id": "TC-QA-002",
            "requirement_id": "QA-FR-04",
            "test_method": "Equivalence Partitioning",
            "title": "Valid up vote",
            "expected_result": "Vote count increases by one.",
            "test_priority": "Medium",
            "risk_score": 65,
        },
    ]

    optimized = optimize_suite_rows(black_box_cases)
    traceability = build_traceability_rows(coverage_items, black_box_cases)

    assert optimized[0]["id"] == "TC-QA-001"
    assert optimized[0]["retained_reason"]
    assert traceability[0]["test_case_ids"] != "None"
    assert traceability[0]["coverage_status"] == "Covered"


def test_evidence_package_maps_assignment_fr_evidence():
    requirement_risks = score_requirement_rows(STRUCTURED)
    test_cases = generate_black_box_cases_from_requirements(STRUCTURED, requirement_risks)
    coverage_payload = identify_coverage_items_from_black_box_cases(test_cases, STRUCTURED, requirement_risks)
    detailed_cases = generate_detailed_test_cases(
        coverage_payload["black_box_test_cases"],
        coverage_payload["coverage_items"],
    )
    analysis = analyze_test_results(
        coverage_payload["coverage_items"],
        detailed_cases,
        coverage_payload["black_box_test_cases"],
        coverage_payload["coverage_mappings"],
    )
    package = build_evidence_package(
        {
            "structured_requirements": STRUCTURED,
            "requirement_risk_scores": requirement_risks,
            "coverage_items": coverage_payload["coverage_items"],
            "coverage_mappings": coverage_payload["coverage_mappings"],
            "black_box_test_cases": coverage_payload["black_box_test_cases"],
            "detailed_test_cases": detailed_cases,
            "result_analysis": analysis,
            "review_log": [{"entry_id": "REV-001"}],
        }
    )

    assert package["assignment_fr_evidence"]["FR1.0_input_parsing"]
    assert package["assignment_fr_evidence"]["FR3.0_black_box_design"]
    assert package["assignment_fr_evidence"]["FR4.0_coverage_mapping"]
    assert package["assignment_fr_evidence"]["FR5.0_detailed_test_design"]
    assert package["assignment_fr_evidence"]["FR7.0_result_analysis"]
    assert package["workflow"].startswith("Requirements -> Risk Analysis -> Test Plan -> Overview Design")


def test_iso_black_box_fallback_maps_coverage_and_detailed_cases():
    requirement_risks = score_requirement_rows(STRUCTURED)
    test_cases = generate_black_box_cases_from_requirements(STRUCTURED, requirement_risks)
    coverage_payload = identify_coverage_items_from_black_box_cases(test_cases, STRUCTURED, requirement_risks)
    detailed_cases = generate_detailed_test_cases(
        coverage_payload["black_box_test_cases"],
        coverage_payload["coverage_items"],
    )
    analysis = analyze_test_results(
        coverage_payload["coverage_items"],
        detailed_cases,
        coverage_payload["black_box_test_cases"],
        coverage_payload["coverage_mappings"],
    )

    assert {row["technique"] for row in test_cases} == {
        "Equivalence Partitioning",
        "Boundary Value Analysis",
        "Decision Table Testing",
    }
    assert {row["coverage_label"].split("-")[0] for row in coverage_payload["coverage_items"]} == {"EP", "BV", "DT"}
    assert all(
        not any(field in row for field in ("coverage", "coverage_item_id", "coverage_item_ids"))
        for row in coverage_payload["black_box_test_cases"]
    )
    assert len(detailed_cases) == len(coverage_payload["coverage_items"])
    assert analysis["coverage_summary"]["coverage_rate"] == 100.0


def test_detailed_solution_modes_cover_all_items_from_mappings():
    requirement_risks = score_requirement_rows(STRUCTURED)
    test_cases = generate_black_box_cases_from_requirements(STRUCTURED, requirement_risks)
    coverage_payload = identify_coverage_items_from_black_box_cases(test_cases, STRUCTURED, requirement_risks)
    coverage_items = [
        {key: value for key, value in item.items() if key not in {"source_test_case_ids", "linked_test_cases"}}
        for item in coverage_payload["coverage_items"]
    ]
    all_coverage_ids = {item["coverage_id"] for item in coverage_items}

    solution1 = generate_detailed_test_cases(
        coverage_payload["black_box_test_cases"],
        coverage_items,
        mode="solution1",
        coverage_mappings=coverage_payload["coverage_mappings"],
    )
    solution2 = generate_detailed_test_cases(
        coverage_payload["black_box_test_cases"],
        coverage_items,
        mode="solution2",
        coverage_mappings=coverage_payload["coverage_mappings"],
    )
    solution3 = generate_detailed_test_cases(
        coverage_payload["black_box_test_cases"],
        coverage_items,
        mode="solution3",
        coverage_mappings=coverage_payload["coverage_mappings"],
    )
    solution4 = generate_detailed_test_cases(
        coverage_payload["black_box_test_cases"],
        coverage_items,
        mode="solution4",
        coverage_mappings=coverage_payload["coverage_mappings"],
    )
    bundle = build_detailed_solution_bundle(
        coverage_payload["black_box_test_cases"],
        coverage_items,
        coverage_mappings=coverage_payload["coverage_mappings"],
        selected_mode="balanced",
    )

    assert len(solution1) == len(coverage_items)
    assert all(len(row["covered_coverage_items"]) == 1 for row in solution1)
    assert len(solution3) == len(coverage_items)
    assert all("Maximum Isolation Suite" in row["title"] for row in solution3)
    assert all("Maximum Isolation Suite" in row["isolation_strategy"] for row in solution3)
    assert len(solution2) < len(coverage_items)
    assert len(solution4) < len(coverage_items)
    assert {cid for row in solution2 for cid in row["covered_coverage_items"]} == all_coverage_ids
    assert {cid for row in solution4 for cid in row["covered_coverage_items"]} == all_coverage_ids
    assert all(row["source_black_box_case_ids"] for row in solution4)
    assert bundle["selected_solution"] == "solution4"
    assert bundle["detailed_test_cases"] == bundle["all_solutions"]["solution4"]["test_cases"]


def test_ieee829_document_blocks_generate_english_markdown():
    requirement_risks = score_requirement_rows(STRUCTURED)
    test_cases = generate_black_box_cases_from_requirements(STRUCTURED, requirement_risks)
    coverage_payload = identify_coverage_items_from_black_box_cases(test_cases, STRUCTURED, requirement_risks)
    detailed_cases = generate_detailed_test_cases(
        coverage_payload["black_box_test_cases"],
        coverage_payload["coverage_items"],
    )
    analysis = analyze_test_results(
        coverage_payload["coverage_items"],
        detailed_cases,
        coverage_payload["black_box_test_cases"],
        coverage_payload["coverage_mappings"],
    )

    plan = generate_test_plan(
        raw_requirements="Bootcamp Q&A users can vote, answer, and accept answers.",
        designer_intent="Generate English test documentation for the Q&A module.",
    )
    design = generate_test_design_specification(
        STRUCTURED,
        requirement_risks,
        coverage_payload["coverage_items"],
        coverage_payload["coverage_mappings"],
        detailed_cases,
    )
    document = assemble_ieee829_document(
        test_plan=plan,
        test_design_specification=design,
        structured_requirements=STRUCTURED,
        risk_analysis=requirement_risks,
        black_box_test_cases=coverage_payload["black_box_test_cases"],
        coverage_items=coverage_payload["coverage_items"],
        coverage_mappings=coverage_payload["coverage_mappings"],
        detailed_test_cases=detailed_cases,
        result_analysis=analysis,
    )

    assert plan["document_type"] == "Test Plan"
    assert plan["language"] == "en-US"
    assert "plan_context" in plan
    assert "workflow_plan" in plan
    assert design["document_type"] == "Overview Design"
    assert "design_context" in design
    assert "coverage_model" in design
    assert "Test Plan -> Overview Design" in design["design_context"]["workflow_rule"]
    assert "## 1. Test Plan" in document["markdown"]
    assert "Overview Design" in document["markdown"]
    assert "Structured Requirements" in document["markdown"]
    assert "Detailed Test Case Solutions" in document["markdown"]
    assert not any("\u4e00" <= char <= "\u9fff" for char in document["markdown"])
    assert "coverage_item_id" not in "\n".join(str(row) for row in coverage_payload["black_box_test_cases"])


def test_overview_design_can_be_generated_before_downstream_artifacts():
    requirement_risks = score_requirement_rows(STRUCTURED)
    design = generate_test_design_specification(
        STRUCTURED,
        requirement_risks,
        selected_techniques=["State Transition Testing"],
        detailed_case_strategy="solution4",
    )

    assert design["title"].endswith("Overview Design")
    assert design["design_inputs"]["coverage_item_count"] == 0
    assert design["design_inputs"]["detailed_test_case_count"] == 0
    assert design["design_inputs"]["selected_techniques"] == [
        "Equivalence Partitioning",
        "Boundary Value Analysis",
        "Decision Table Testing",
    ]
    assert "Traceability Matrix" in design["design_context"]["workflow_rule"]
