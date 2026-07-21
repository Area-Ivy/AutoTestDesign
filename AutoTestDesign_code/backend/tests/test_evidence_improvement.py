from autotestdesign.evidence_improvement import _build_improvement_prompt


def test_improvement_prompt_mentions_required_output_key():
    prompt = _build_improvement_prompt(
        coverage_gaps=[{"coverage_item_id": "COV-001"}],
        traceability_rows=[{"coverage_item_id": "COV-001", "coverage_status": "Uncovered"}],
    )

    assert "improvements" in prompt
    assert "improvement_action" in prompt
    assert "new_test_case" in prompt
