from pathlib import Path

from autotestdesign.models import CoverageItem, Strategy, TestCase as ArtifactTestCase
from autotestdesign.exporter import artifacts_to_excel_bytes, artifacts_to_json, test_cases_to_csv
from autotestdesign.pipeline import build_artifacts, build_from_csv
from autotestdesign.parser import load_requirements_from_csv


SAMPLE = Path("sample_data/bootcamp_qa_requirements.csv")


def test_pipeline_generates_required_artifacts():
    artifacts = build_from_csv(SAMPLE)

    assert len(artifacts.requirements) == 6
    assert len(artifacts.coverage_items) >= 18
    assert len(artifacts.test_cases) >= 12
    assert {case.technique for case in artifacts.test_cases} >= {
        "Equivalence Partitioning",
        "Boundary Value Analysis",
        "Decision Table Testing",
    }
    assert {item.coverage_label.split("-")[0] for item in artifacts.coverage_items} >= {"EP", "BV", "DT"}
    assert artifacts.coverage_mappings
    assert artifacts.detailed_test_cases
    assert artifacts.result_analysis["coverage_summary"]["coverage_rate"] == 100.0
    assert all(0 <= item.risk_score <= 100 for item in artifacts.coverage_items)
    assert all(0 <= case.risk_score <= 100 for case in artifacts.test_cases)
    assert any(risk.priority == "High" for risk in artifacts.risk_scores)
    assert artifacts.optimized_test_cases


def test_parser_extracts_coverage_items_from_requirements():
    artifacts = build_from_csv(SAMPLE)
    structured = {item.requirement.requirement_id: item for item in artifacts.structured_requirements}

    validation = structured["QA-FR-01"]
    item_types = {item.item_type for item in validation.coverage_items}
    assert "Input Field" in item_types
    assert "Equivalence Partition" in item_types
    assert any("session" in item.name.lower() for item in validation.coverage_items)


def test_exports_are_structured():
    artifacts = build_from_csv(SAMPLE)

    assert '"requirements"' in artifacts_to_json(artifacts)
    assert "test_id,requirement_id,title" in test_cases_to_csv(artifacts.test_cases)
    assert "risk_score" in test_cases_to_csv(artifacts.test_cases)
    assert artifacts_to_excel_bytes(artifacts).startswith(b"PK")


def test_generation_performance_under_two_seconds():
    artifacts = build_from_csv(SAMPLE)
    assert artifacts.generation_time_seconds < 2.0


def test_pipeline_defaults_to_deterministic_mode():
    artifacts = build_from_csv(SAMPLE)

    assert artifacts.ai_analysis == {}


def test_coverage_overrides_flow_back_into_artifacts():
    requirements = load_requirements_from_csv(SAMPLE)
    overrides = {
        "QA-FR-01": [
            CoverageItem(
                item_id="QA-FR-01-CI-AI-ONLY",
                requirement_id="QA-FR-01",
                item_type="Condition",
                name="custom condition",
                description="Designer-promoted condition coverage.",
                source="review",
                rationale="Force regenerated suite to retain this review-approved condition.",
            )
        ]
    }

    artifacts = build_artifacts(requirements, coverage_overrides=overrides)
    structured = {item.requirement.requirement_id: item for item in artifacts.structured_requirements}

    assert [item.item_id for item in structured["QA-FR-01"].coverage_items] == ["QA-FR-01-CI-AI-ONLY"]
    assert "Decision Table Testing" in {
        case.technique for case in artifacts.test_cases if case.requirement_id == "QA-FR-01"
    }


def test_strategy_overrides_are_retained_as_advanced_metadata_without_changing_default_iso_suite():
    requirements = load_requirements_from_csv(SAMPLE)
    overrides = {
        "QA-FR-01": Strategy(
            requirement_id="QA-FR-01",
            techniques=["Equivalence Partitioning"],
            rationale="Focus only on EP for this requirement.",
        )
    }

    artifacts = build_artifacts(requirements, strategy_overrides=overrides)
    lr001_techniques = {
        case.technique
        for case in artifacts.test_cases
        if case.requirement_id == "QA-FR-01"
    }

    assert lr001_techniques == {
        "Equivalence Partitioning",
        "Boundary Value Analysis",
        "Decision Table Testing",
    }
    assert next(strategy for strategy in artifacts.strategies if strategy.requirement_id == "QA-FR-01").techniques == ["Equivalence Partitioning"]


def test_pipeline_exposes_complete_assignment_stage_artifacts():
    artifacts = build_from_csv(SAMPLE)
    stage_names = [row["stage"] for row in artifacts.stage_summary]

    assert stage_names == [
        "Requirement Structuring",
        "Risk Analysis",
        "Black-Box Test Case Generation",
        "Coverage Item Identification",
        "Detailed Test Case Generation",
        "Result Analysis",
    ]
    assert len(artifacts.coverage_risk_scores) == len(artifacts.coverage_items)
    assert len(artifacts.coverage_strategies) == len(artifacts.coverage_items)
    assert artifacts.black_box_test_cases
    assert artifacts.coverage_mappings
    assert artifacts.detailed_test_cases
    assert artifacts.traceability_rows
    assert artifacts.execution_results
    assert all("duration_seconds" in row for row in artifacts.stage_summary)


def test_coverage_strategy_and_traceability_preserve_required_fields():
    artifacts = build_from_csv(SAMPLE)

    strategy = artifacts.coverage_strategies[0]
    assert {
        "coverage_item_id",
        "requirement_id",
        "risk_id",
        "risk_score",
        "selected_methods",
        "coverage_criterion",
        "target_coverage_level",
    } <= set(strategy)
    assert all(row["coverage_item_id"] for row in artifacts.coverage_risk_scores)
    assert all(row["requirement_id"] for row in artifacts.traceability_rows)
    assert all(row["coverage_label"] for row in artifacts.traceability_rows)


def test_test_case_overrides_persist_in_final_artifacts():
    base = build_from_csv(SAMPLE)
    target = base.test_cases[0]
    overridden = ArtifactTestCase(
        test_id=target.test_id,
        requirement_id=target.requirement_id,
        title=target.title,
        technique=target.technique,
        priority=target.priority,
        coverage_item_ids=target.coverage_item_ids,
        preconditions=target.preconditions,
        steps=target.steps,
        test_data=target.test_data,
        expected_result="Designer-reviewed expected result.",
        traceability=target.traceability,
        automated=target.automated,
        skill_ids=target.skill_ids,
    )

    artifacts = build_artifacts(base.requirements, test_case_overrides={target.test_id: overridden})
    updated = next(case for case in artifacts.test_cases if case.test_id == target.test_id)

    assert updated.expected_result == "Designer-reviewed expected result."
    assert artifacts.result_analysis["traceability_matrix"]
    assert artifacts.improvement_evidence["revised_test_cases"] == 1
