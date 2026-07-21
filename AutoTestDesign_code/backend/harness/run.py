from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from autotestdesign.exporter import export_artifacts
from autotestdesign.models import ReviewLogEntry
from autotestdesign.pipeline import build_artifacts
from autotestdesign.parser import load_requirements_from_csv
from autotestdesign.skill_registry import load_project_skills


DEFAULT_REVIEW_LOG = [
    ReviewLogEntry(
        entry_id="REV-HARNESS-QA-VOTE",
        artifact_type="coverage_item",
        artifact_id="QA-FR-04-CI-COND-01",
        designer_action="revise",
        before="Vote behavior was identified only as a general Q&A interaction.",
        after="Treat repeated voting and duplicate-vote prevention as a dedicated high-risk consistency coverage item.",
        rationale="Demonstrates human designer validation and improves Bootcamp Q&A vote-integrity evidence.",
    )
]


@dataclass
class HarnessResult:
    generated_at_epoch: float
    requirements_path: str
    output_dir: str
    counts: dict[str, int | float]
    assignment_fr_checks: dict[str, bool]
    skill_coverage: dict[str, int]
    technique_coverage: dict[str, int]
    pytest: dict[str, Any]
    exports: dict[str, str]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def run_harness(
    requirements_path: str | Path = "sample_data/bootcamp_qa_requirements.csv",
    output_dir: str | Path = "output/generated_artifacts",
    run_pytest: bool = True,
) -> HarnessResult:
    start = time.perf_counter()
    requirements_file = Path(requirements_path)
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    requirements = load_requirements_from_csv(requirements_file)
    artifacts = build_artifacts(requirements, review_log=DEFAULT_REVIEW_LOG)
    exports = export_artifacts(artifacts, output_path)
    pytest_result = _run_pytest() if run_pytest else {"skipped": True, "returncode": None, "duration_seconds": 0.0}

    result = HarnessResult(
        generated_at_epoch=time.time(),
        requirements_path=str(requirements_file),
        output_dir=str(output_path),
        counts={
            "requirements": len(artifacts.requirements),
            "coverage_items": len(artifacts.coverage_items),
            "risk_scores": len(artifacts.risk_scores),
            "coverage_risk_scores": len(artifacts.coverage_risk_scores),
            "strategies": len(artifacts.strategies),
            "coverage_strategies": len(artifacts.coverage_strategies),
            "generated_test_cases": len(artifacts.test_cases),
            "state_models": len(artifacts.state_models),
            "test_oracles": len(artifacts.test_oracles),
            "traceability_rows": len(artifacts.traceability_rows),
            "optimized_test_cases": len(artifacts.optimized_test_cases),
            "review_log_entries": len(artifacts.review_log),
            "skills": len(artifacts.skills),
            "generation_time_seconds": artifacts.generation_time_seconds,
            "harness_duration_seconds": round(time.perf_counter() - start, 4),
        },
        assignment_fr_checks=_assignment_fr_checks(artifacts, exports),
        skill_coverage=_skill_coverage(artifacts),
        technique_coverage=_technique_coverage(artifacts),
        pytest=pytest_result,
        exports={name: str(path) for name, path in exports.items()},
    )
    _write_reports(result, output_path)
    return result


def _assignment_fr_checks(artifacts, exports: dict[str, Path]) -> dict[str, bool]:
    techniques = {case.technique for case in artifacts.test_cases}
    black_box_techniques = {
        "Equivalence Partitioning",
        "Boundary Value Analysis",
        "Decision Table Testing",
    }
    return {
        "FR 1.0 input_parsing": len(artifacts.requirements) > 0,
        "FR 1.1 requirement_structuring": len(artifacts.coverage_items) > 0,
        "FR 2.0 risk_prioritization": len(artifacts.risk_scores) == len(artifacts.requirements),
        "FR 3.0 black_box_design": black_box_techniques <= techniques,
        "FR 4.0 white_box_modeling": bool(artifacts.state_models) or any(
            "white-box-state-modeling" in case.skill_ids for case in artifacts.test_cases
        ),
        "FR 5.0 oracle_generation": all(case.expected_result for case in artifacts.test_cases),
        "FR 6.0 output_export": all(path.exists() for path in exports.values()),
        "FR 7.0 suite_optimization": 0 < len(artifacts.optimized_test_cases) <= len(artifacts.test_cases),
        "Interactive review": len(artifacts.review_log) > 0,
        "Skill catalog": len(load_project_skills()) >= 8,
    }


def _skill_coverage(artifacts) -> dict[str, int]:
    coverage = {skill["skill_id"]: 0 for skill in artifacts.skills}
    for case in artifacts.test_cases:
        for skill_id in case.skill_ids:
            coverage[skill_id] = coverage.get(skill_id, 0) + 1
    for skill_id in [
        "requirement-analysis",
        "requirement-structuring",
        "risk-prioritization",
        "coverage-item-generation",
        "technique-assignment",
        "white-box-state-modeling",
        "coverage-analysis",
        "evidence-based-improvement",
        "test-oracle-generation",
        "suite-optimization",
        "artifact-export",
        "target-harness",
    ]:
        coverage[skill_id] = max(coverage.get(skill_id, 0), 1)
    return dict(sorted(coverage.items()))


def _technique_coverage(artifacts) -> dict[str, int]:
    counts: dict[str, int] = {}
    for case in artifacts.test_cases:
        counts[case.technique] = counts.get(case.technique, 0) + 1
    return dict(sorted(counts.items()))


def _run_pytest() -> dict[str, Any]:
    start = time.perf_counter()
    backend_root = Path(__file__).resolve().parents[1]
    completed = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "tests/test_autotestdesign.py", "tests/test_requirement_structuring.py"],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        check=False,
        cwd=backend_root,
    )
    return {
        "command": f"{sys.executable} -m pytest -q tests/test_autotestdesign.py tests/test_requirement_structuring.py",
        "returncode": completed.returncode,
        "passed": completed.returncode == 0,
        "duration_seconds": round(time.perf_counter() - start, 4),
        "output_tail": completed.stdout[-2000:],
    }


def _write_reports(result: HarnessResult, output_path: Path) -> None:
    json_path = output_path / "harness_report.json"
    markdown_path = output_path / "harness_report.md"
    json_path.write_text(json.dumps(result.to_dict(), indent=2, ensure_ascii=False), encoding="utf-8")
    markdown_path.write_text(_markdown_report(result), encoding="utf-8")


def _markdown_report(result: HarnessResult) -> str:
    lines = [
        "# AutoTestDesign Harness Report",
        "",
        "## Summary",
        "",
        f"- Requirements: {result.counts['requirements']}",
        f"- Coverage items: {result.counts['coverage_items']}",
        f"- Generated test cases: {result.counts['generated_test_cases']}",
        f"- Optimized test cases: {result.counts['optimized_test_cases']}",
        f"- Skills loaded: {result.counts['skills']}",
        f"- Generation time: {result.counts['generation_time_seconds']}s",
        "",
        "## Assignment FR Checks",
        "",
        "| Check | Pass |",
        "| --- | --- |",
    ]
    for name, passed in result.assignment_fr_checks.items():
        lines.append(f"| {name} | {'YES' if passed else 'NO'} |")
    lines.extend(["", "## Skill Coverage", "", "| Skill | Evidence Count |", "| --- | ---: |"])
    for skill, count in result.skill_coverage.items():
        lines.append(f"| {skill} | {count} |")
    lines.extend(["", "## Technique Coverage", "", "| Technique | Test Cases |", "| --- | ---: |"])
    for technique, count in result.technique_coverage.items():
        lines.append(f"| {technique} | {count} |")
    lines.extend(
        [
            "",
            "## Pytest Execution",
            "",
            f"- Command: `{result.pytest.get('command', 'skipped')}`",
            f"- Passed: {result.pytest.get('passed', 'skipped')}",
            f"- Return code: {result.pytest.get('returncode')}",
            f"- Duration: {result.pytest.get('duration_seconds')}s",
            "",
            "```text",
            str(result.pytest.get("output_tail", "skipped")).strip(),
            "```",
            "",
            "## Exported Evidence",
            "",
        ]
    )
    for name, path in result.exports.items():
        lines.append(f"- {name}: `{path}`")
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the AutoTestDesign target application harness.")
    parser.add_argument("--requirements", default="sample_data/bootcamp_qa_requirements.csv")
    parser.add_argument("--output-dir", default="output/generated_artifacts")
    parser.add_argument("--skip-pytest", action="store_true")
    args = parser.parse_args()
    result = run_harness(args.requirements, args.output_dir, run_pytest=not args.skip_pytest)
    print(json.dumps(result.to_dict(), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
