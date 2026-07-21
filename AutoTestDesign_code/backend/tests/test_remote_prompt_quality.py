from autotestdesign.black_box_generation import _build_black_box_prompt
from autotestdesign.coverage_analysis import _build_coverage_analysis_prompt
from autotestdesign.coverage_generation import _build_coverage_generation_prompt
from autotestdesign.document_generation import (
    _build_ieee829_document_prompt,
    _build_test_design_prompt,
    _build_test_plan_prompt,
)
from autotestdesign.detailed_test_generation import _build_detailed_test_prompt
from autotestdesign.regeneration import append_regeneration_instructions, normalize_regeneration_context
from autotestdesign.remote_claude import JSON_OUTPUT_END, JSON_OUTPUT_START, build_prompt_with_skills
from autotestdesign.requirement_structuring import _build_raw_requirement_structuring_prompt
from autotestdesign.risk_analysis import _build_risk_analysis_prompt
from autotestdesign.white_box_coverage_generation import _build_white_box_coverage_prompt


def test_remote_prompt_wrapper_makes_skills_binding():
    prompt = build_prompt_with_skills("Return JSON.", ["black-box-test-design"])

    assert "black-box-test-design" in prompt
    assert "SKILL.md" in prompt
    assert "Preserve designer-reviewed IDs" in prompt
    assert "use tools when the skill or task requires it" in prompt
    assert "Do not write the final answer to a file" in prompt
    assert "traceability fields required by the active skill schema" in prompt
    assert JSON_OUTPUT_START in prompt
    assert JSON_OUTPUT_END in prompt


def test_requirement_prompt_references_skill():
    prompt = _build_raw_requirement_structuring_prompt("plain_text", "FR-1: user logs in", "Auth")

    assert "requirement-structuring skill" in prompt
    assert "Output schema" in prompt
    assert "FR-1" in prompt


def test_regeneration_context_requires_non_empty_feedback():
    assert normalize_regeneration_context(None) is None
    assert normalize_regeneration_context({"feedback": "   ", "previous_result": {"rows": []}}) is None

    context = normalize_regeneration_context(
        {
            "feedback": "Make the risk statements more concrete.",
            "previous_result": {"risk_analysis": [{"risk_id": "QA-R-001"}]},
        }
    )

    assert context == {
        "feedback": "Make the risk statements more concrete.",
        "previous_result": {"risk_analysis": [{"risk_id": "QA-R-001"}]},
    }


def test_regeneration_instructions_are_appended_with_feedback_and_previous_result():
    prompt = append_regeneration_instructions(
        "Return JSON.",
        {
            "feedback": "Split broad coverage items into atomic rows.",
            "previous_result": {"coverage_items": [{"coverage_id": "CI-001"}]},
        },
    )

    assert "Return JSON." in prompt
    assert "REGENERATION INSTRUCTIONS" in prompt
    assert "Split broad coverage items into atomic rows." in prompt
    assert '"coverage_id":"CI-001"' in prompt
    assert "must still follow the original output schema exactly" in prompt
    assert "Do not invent requirements" in prompt
    assert "Keep existing IDs stable where possible" in prompt


def test_ai_prompt_builders_include_regeneration_context_when_requested():
    prompt = _build_risk_analysis_prompt(
        [
            {
                "requirement_id": "QA-FR-01",
                "requirement": "Only authenticated users can create answers.",
                "input_fields": "session, answer body",
                "conditions": "anonymous user",
                "expected_action": "reject and redirect to login",
            }
        ],
        regeneration_context={
            "feedback": "Separate authorization and validation risks.",
            "previous_result": {"risk_analysis": [{"risk_id": "QA-R-001", "score": 9}]},
        },
    )

    assert "risk-prioritization skill" in prompt
    assert "REGENERATION INSTRUCTIONS" in prompt
    assert "Separate authorization and validation risks." in prompt
    assert '"risk_id":"QA-R-001"' in prompt


def test_coverage_prompt_references_skill():
    prompt = _build_coverage_generation_prompt(
        [
            {
                "id": "FR-1",
                "requirement_description": "Password length is 8 to 64 characters.",
                "input_fields": ["password"],
                "data_ranges": ["password length: 8-64"],
                "conditions": [],
                "expected_actions": ["reject invalid password"],
                "risk_score": 80,
                "test_priority": "High",
            }
        ]
    )

    assert "coverage-item-generation skill" in prompt
    assert "Output schema" in prompt
    assert "Return the final answer in this exact stdout shape" in prompt
    assert "Do not output summaries" in prompt
    assert "coverage_id" in prompt
    assert "risk_analysis" in prompt
    assert "FR-1" in prompt


def test_black_box_prompt_references_skill():
    prompt = _build_black_box_prompt(
        [
            {
                "id": "CI-FR-1-01",
                "requirement_id": "FR-1",
                "test_point": "password below minimum is rejected",
                "coverage_dimension": "边界值",
                "suggested_test_method": "Boundary Value Analysis",
                "test_priority": "High",
            }
        ]
    )

    assert "black-box-test-design skill" in prompt
    assert "Output schema" in prompt
    assert "CI-FR-1-01" in prompt


def test_white_box_prompt_references_skill_and_workspace():
    prompt = _build_white_box_coverage_prompt([], [], "/tmp/project", "auth")

    assert "white-box-coverage-generation skill" in prompt
    assert "Workspace" in prompt
    assert "Output schema" in prompt


def test_coverage_analysis_prompt_references_skill():
    prompt = _build_coverage_analysis_prompt([], [], [], [])

    assert "coverage-analysis skill" in prompt
    assert "Output schema" in prompt


def test_detailed_prompt_references_multi_solution_contract():
    prompt = _build_detailed_test_prompt(
        black_box_test_cases=[{"case_id": "TC-BB-001"}],
        coverage_items=[{"coverage_id": "CI-001"}],
        coverage_mappings=[{"coverage_id": "CI-001", "test_case_ids": ["TC-BB-001"]}],
        mode="solution4",
        include_all_solutions=True,
    )

    assert "detailed-test-generation skill" in prompt
    assert "include_all_solutions" in prompt
    assert "selected_solution" in prompt
    assert "all_solutions" in prompt
    assert "solution_summary" in prompt
    assert "coverage_mappings as the source" in prompt
    assert "solution4" in prompt


def test_ieee829_document_prompts_reference_skills_and_english_contract():
    plan_prompt = _build_test_plan_prompt(
        structured_requirements=[{"requirement_id": "QA-FR-01"}],
        risk_analysis=[{"risk_id": "QA-R-001"}],
        target_module="Bootcamp Q&A",
        designer_intent="Generate English documentation",
        raw_requirements="Only authenticated users can access Q&A pages.",
        selected_techniques=["Equivalence Partitioning"],
        detailed_case_strategy="solution1",
        language="en-US",
    )
    design_prompt = _build_test_design_prompt(
        structured_requirements=[{"requirement_id": "QA-FR-01"}],
        risk_analysis=[{"risk_id": "QA-R-001"}],
        coverage_items=[{"coverage_id": "CI-001"}],
        coverage_mappings=[{"coverage_id": "CI-001", "test_case_ids": ["TC-BB-001"]}],
        detailed_test_cases=[{"test_case_id": "DTC-001", "covered_coverage_items": ["CI-001"]}],
        target_module="Bootcamp Q&A",
        designer_intent="Generate English documentation",
        selected_techniques=["Boundary Value Analysis"],
        detailed_case_strategy="solution1",
        language="en-US",
    )
    assembly_prompt = _build_ieee829_document_prompt(
        test_plan={"document_type": "Test Plan"},
        test_design_specification={"document_type": "Overview Design"},
        structured_requirements=[],
        risk_analysis=[],
        black_box_test_cases=[],
        coverage_items=[],
        coverage_mappings=[],
        detailed_test_cases=[],
        result_analysis={},
        target_module="Bootcamp Q&A",
        language="en-US",
    )

    assert "ieee829-test-plan skill" in plan_prompt
    assert "test_plan" in plan_prompt
    assert "English Test Plan" in plan_prompt
    assert "plan_context" in plan_prompt
    assert "workflow_plan" in plan_prompt
    assert "raw_requirements" in plan_prompt
    assert "Requirements -> Risk Analysis -> Test Plan -> Overview Design" in plan_prompt
    assert "Fixed primary techniques" in plan_prompt
    assert "ieee829-test-design skill" in design_prompt
    assert "Overview Design" in design_prompt
    assert "English prose" in design_prompt
    assert "design_context" in design_prompt
    assert "coverage_model" in design_prompt
    assert "coverage_item_id" in design_prompt
    assert "Coverage items, coverage mappings, detailed test cases" in design_prompt
    assert "do not require them and do not invent them when absent" in design_prompt
    assert "ieee829-document-assembly skill" in assembly_prompt
    assert "integrated_ieee829_document" in assembly_prompt
    assert "English markdown content" in assembly_prompt
