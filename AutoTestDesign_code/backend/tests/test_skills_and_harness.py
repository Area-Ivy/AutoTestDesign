from pathlib import Path

from harness import run_harness
from autotestdesign.pipeline import build_from_csv
from autotestdesign.skill_registry import load_project_skills


def test_project_skills_are_discoverable():
    skills = load_project_skills()
    skill_ids = {skill.skill_id for skill in skills}

    assert {
        "requirement-analysis",
        "requirement-structuring",
        "risk-prioritization",
        "black-box-test-design",
        "white-box-state-modeling",
        "oracle-generation",
        "suite-optimization",
        "artifact-export",
        "target-harness",
        "ieee829-test-plan",
        "ieee829-test-design",
        "ieee829-document-assembly",
    } <= skill_ids


def test_core_remote_skills_contain_quality_gates():
    skill_root = Path(__file__).resolve().parents[1] / "project_skills"
    required_phrases = {
        "requirement-structuring": ["Quality Rules", "no markdown, comments, or extra metadata"],
        "coverage-item-generation": ["Quality Rules", "specific and testable"],
        "black-box-test-design": ["Quality", "concrete `expected_result`"],
        "white-box-coverage-generation": ["Inspect the actual implementation", "Quality Gates"],
        "code-white-box-test-design": ["actual source evidence", "Quality Gates"],
        "test-oracle-generation": ["review_required", "Do not invent"],
        "coverage-analysis": ["Partially Covered", "Quality Gates"],
        "evidence-based-improvement": ["newly added valid coverage items", "Quality Gates"],
        "suite-optimization": ["selected_test_ids", "Quality Gates"],
        "artifact-export": ["human review log", "Quality Gates"],
        "ieee829-test-plan": ["Test Plan", "Quality Rules"],
        "ieee829-test-design": ["Overview Design", "Workflow Rules"],
        "ieee829-document-assembly": ["Required Section Order", "Quality Rules"],
    }

    for skill_id, phrases in required_phrases.items():
        content = (skill_root / skill_id / "SKILL.md").read_text(encoding="utf-8")
        for phrase in phrases:
            assert phrase in content


def test_test_cases_include_skill_traceability():
    artifacts = build_from_csv("sample_data/bootcamp_qa_requirements.csv")

    assert artifacts.skills
    assert all(case.skill_ids for case in artifacts.test_cases)
    assert any("black-box-test-design" in case.skill_ids for case in artifacts.test_cases)
    assert any("black-box-test-design" in case.skill_ids for case in artifacts.test_cases)


def test_harness_generates_evidence_reports(tmp_path):
    result = run_harness(
        requirements_path="sample_data/bootcamp_qa_requirements.csv",
        output_dir=tmp_path,
        run_pytest=False,
    )

    assert result.assignment_fr_checks["FR 1.0 input_parsing"]
    assert result.assignment_fr_checks["FR 3.0 black_box_design"]
    assert result.counts["generated_test_cases"] >= result.counts["optimized_test_cases"] > 0
    assert result.skill_coverage["black-box-test-design"] > 0
    assert (tmp_path / "harness_report.json").exists()
    assert (tmp_path / "harness_report.md").exists()
    assert Path(result.exports["json"]).exists()
