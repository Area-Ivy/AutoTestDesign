from autotestdesign.coverage_analysis import _build_coverage_analysis_prompt
from autotestdesign.workflow_service import analyze_test_results


def test_coverage_analysis_prompt_mentions_required_output_keys():
    prompt = _build_coverage_analysis_prompt(
        coverage_items=[{"id": "COV-001"}],
        black_box_test_cases=[{"id": "TC-001"}],
        state_test_sequences=[{"id": "SEQ-001"}],
        white_box_test_artifacts=[{"id": "WB-001"}],
    )

    assert "coverage_summary" in prompt
    assert "coverage_gaps" in prompt
    assert "traceability_rows" in prompt


def test_result_analysis_uses_detailed_cases_and_coverage_mappings():
    result = analyze_test_results(
        coverage_items=[
            {
                "coverage_id": "CI-001",
                "coverage_label": "BV-001",
                "coverage_item": "minimum password length boundary",
                "method": "Boundary Value Analysis",
                "requirement": "FR-01",
            }
        ],
        detailed_test_cases=[
            {
                "test_case_id": "DTC-001",
                "covered_coverage_items": ["CI-001"],
            }
        ],
        black_box_test_cases=[
            {
                "case_id": "TC-001",
                "coverage_item_id": "CI-001",
                "technique": "Boundary Value Analysis",
            }
        ],
        coverage_mappings=[
            {
                "coverage_id": "CI-001",
                "coverage_label": "BV-001",
                "test_case_ids": ["TC-001"],
                "technique": "Boundary Value Analysis",
                "coverage_status": "Covered",
            }
        ],
    )

    assert result["coverage_summary"]["coverage_rate"] == 100.0
    assert result["mapping_matrix"][0]["detailed_test_case_ids"] == ["DTC-001"]
    assert result["mapping_matrix"][0]["test_case_ids"] == ["TC-001"]
