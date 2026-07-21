from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

from .id_utils import default_risk_id


@dataclass
class RequirementInput:
    requirement_id: str
    module: str
    title: str
    raw_text: str
    source: str = "manual"
    version: str = "1.0"
    business_priority: str = "Medium"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class CoverageItem:
    item_id: str
    requirement_id: str
    item_type: str
    name: str
    description: str
    risk_id: str = ""
    risk_score: int = 50
    data_range: str = ""
    source: str = "auto"
    rationale: str = ""
    coverage_criterion: str = ""
    target_coverage_level: str = ""
    parent_item_id: str = ""
    coverage_label: str = ""
    source_test_case_ids: list[str] = field(default_factory=list)
    coverage_status: str = "Uncovered"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class StructuredRequirement:
    requirement: RequirementInput
    coverage_items: list[CoverageItem] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["requirement"] = self.requirement.to_dict()
        data["coverage_items"] = [item.to_dict() for item in self.coverage_items]
        return data


@dataclass
class RiskScore:
    requirement_id: str
    likelihood: int
    impact: int
    security_impact: int
    complexity: int
    usage_frequency: int
    total_score: float
    priority: str
    rationale: str
    risk_category: str = "Functional"
    residual_risk: str = ""
    risk_id: str = ""

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["risk_id"] = self.risk_id or default_risk_id(self.requirement_id)
        return data


@dataclass
class Strategy:
    requirement_id: str
    techniques: list[str]
    rationale: str
    entry_criteria: list[str] = field(default_factory=list)
    exit_criteria: list[str] = field(default_factory=list)
    test_environment_needs: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class TestCase:
    test_id: str
    requirement_id: str
    title: str
    technique: str
    priority: str
    coverage_item_ids: list[str]
    preconditions: list[str]
    steps: list[str]
    test_data: dict[str, Any]
    expected_result: str
    traceability: str
    risk_id: str = ""
    risk_score: int = 50
    automated: bool = False
    skill_ids: list[str] = field(default_factory=list)
    post_conditions: list[str] = field(default_factory=list)
    test_level: str = "System"
    test_type: str = "Functional"
    execution_status: str = "Not Run"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ReviewLogEntry:
    entry_id: str
    artifact_type: str
    artifact_id: str
    designer_action: str
    before: str
    after: str
    rationale: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ProjectArtifacts:
    requirements: list[RequirementInput]
    structured_requirements: list[StructuredRequirement]
    coverage_items: list[CoverageItem]
    risk_scores: list[RiskScore]
    strategies: list[Strategy]
    test_cases: list[TestCase]
    optimized_test_cases: list[TestCase]
    review_log: list[ReviewLogEntry]
    generation_time_seconds: float
    coverage_risk_scores: list[dict[str, Any]] = field(default_factory=list)
    coverage_strategies: list[dict[str, Any]] = field(default_factory=list)
    black_box_test_cases: list[TestCase] = field(default_factory=list)
    coverage_mappings: list[dict[str, Any]] = field(default_factory=list)
    detailed_test_cases: list[dict[str, Any]] = field(default_factory=list)
    state_models: list[dict[str, Any]] = field(default_factory=list)
    test_oracles: list[dict[str, Any]] = field(default_factory=list)
    traceability_rows: list[dict[str, Any]] = field(default_factory=list)
    execution_results: list[dict[str, Any]] = field(default_factory=list)
    stage_summary: list[dict[str, Any]] = field(default_factory=list)
    skills: list[dict[str, Any]] = field(default_factory=list)
    ai_analysis: dict[str, Any] = field(default_factory=dict)
    project_concept: dict[str, Any] = field(default_factory=dict)
    prompt_design: list[dict[str, Any]] = field(default_factory=list)
    result_analysis: dict[str, Any] = field(default_factory=dict)
    improvement_evidence: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "requirements": [item.to_dict() for item in self.requirements],
            "structured_requirements": [item.to_dict() for item in self.structured_requirements],
            "coverage_items": [item.to_dict() for item in self.coverage_items],
            "risk_scores": [item.to_dict() for item in self.risk_scores],
            "strategies": [item.to_dict() for item in self.strategies],
            "coverage_risk_scores": self.coverage_risk_scores,
            "coverage_strategies": self.coverage_strategies,
            "black_box_test_cases": [item.to_dict() for item in self.black_box_test_cases],
            "coverage_mappings": self.coverage_mappings,
            "detailed_test_cases": self.detailed_test_cases,
            "test_cases": [item.to_dict() for item in self.test_cases],
            "optimized_test_cases": [item.to_dict() for item in self.optimized_test_cases],
            "state_models": self.state_models,
            "test_oracles": self.test_oracles,
            "traceability_rows": self.traceability_rows,
            "execution_results": self.execution_results,
            "stage_summary": self.stage_summary,
            "review_log": [item.to_dict() for item in self.review_log],
            "generation_time_seconds": self.generation_time_seconds,
            "skills": self.skills,
            "ai_analysis": self.ai_analysis,
            "project_concept": self.project_concept,
            "prompt_design": self.prompt_design,
            "result_analysis": self.result_analysis,
            "improvement_evidence": self.improvement_evidence,
        }
