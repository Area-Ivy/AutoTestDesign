from __future__ import annotations

import json
from io import BytesIO, StringIO
from pathlib import Path
from typing import Any

import pandas as pd

from .models import ProjectArtifacts, TestCase


def artifacts_to_json(artifacts: ProjectArtifacts) -> str:
    return json.dumps(artifacts.to_dict(), indent=2, ensure_ascii=False)


def test_cases_to_csv(test_cases: list[TestCase]) -> str:
    frame = pd.DataFrame([_flatten_test_case(case) for case in test_cases])
    buffer = StringIO()
    frame.to_csv(buffer, index=False)
    return buffer.getvalue()


def artifacts_to_excel_bytes(artifacts: ProjectArtifacts) -> bytes:
    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        pd.DataFrame([item.to_dict() for item in artifacts.requirements]).to_excel(writer, sheet_name="Requirements", index=False)
        pd.DataFrame([artifacts.project_concept]).to_excel(writer, sheet_name="Concept", index=False)
        pd.DataFrame([item.to_dict() for item in artifacts.coverage_items]).to_excel(writer, sheet_name="Coverage Items", index=False)
        pd.DataFrame([item.to_dict() for item in artifacts.risk_scores]).to_excel(writer, sheet_name="Risk Scores", index=False)
        pd.DataFrame([item.to_dict() for item in artifacts.strategies]).to_excel(writer, sheet_name="Strategies", index=False)
        pd.DataFrame([_flatten_mapping(item) for item in artifacts.coverage_risk_scores]).to_excel(writer, sheet_name="Coverage Risk", index=False)
        pd.DataFrame([_flatten_mapping(item) for item in artifacts.coverage_strategies]).to_excel(writer, sheet_name="Coverage Strategy", index=False)
        pd.DataFrame([_flatten_test_case(item) for item in artifacts.test_cases]).to_excel(writer, sheet_name="Test Cases", index=False)
        pd.DataFrame([_flatten_test_case(item) for item in artifacts.optimized_test_cases]).to_excel(writer, sheet_name="Optimized Suite", index=False)
        pd.DataFrame([_flatten_mapping(item) for item in artifacts.state_models]).to_excel(writer, sheet_name="State Models", index=False)
        pd.DataFrame([_flatten_mapping(item) for item in artifacts.test_oracles]).to_excel(writer, sheet_name="Test Oracles", index=False)
        pd.DataFrame([_flatten_mapping(item) for item in artifacts.traceability_rows]).to_excel(writer, sheet_name="Traceability", index=False)
        pd.DataFrame([_flatten_mapping(item) for item in artifacts.execution_results]).to_excel(writer, sheet_name="Execution Results", index=False)
        pd.DataFrame([_flatten_mapping(item) for item in artifacts.stage_summary]).to_excel(writer, sheet_name="Stage Summary", index=False)
        pd.DataFrame([item.to_dict() for item in artifacts.review_log]).to_excel(writer, sheet_name="Review Log", index=False)
        pd.DataFrame(artifacts.skills).to_excel(writer, sheet_name="Skills", index=False)
        pd.DataFrame(artifacts.prompt_design).to_excel(writer, sheet_name="Prompt Design", index=False)
        pd.DataFrame([artifacts.result_analysis]).to_excel(writer, sheet_name="Result Analysis", index=False)
        pd.DataFrame([artifacts.improvement_evidence]).to_excel(writer, sheet_name="Improvement", index=False)
    return output.getvalue()


def export_artifacts(artifacts: ProjectArtifacts, output_dir: str | Path) -> dict[str, Path]:
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    json_path = output_path / "autotestdesign_artifacts.json"
    csv_path = output_path / "generated_test_cases.csv"
    optimized_csv_path = output_path / "optimized_test_suite.csv"
    xlsx_path = output_path / "autotestdesign_artifacts.xlsx"

    json_path.write_text(artifacts_to_json(artifacts), encoding="utf-8")
    csv_path.write_text(test_cases_to_csv(artifacts.test_cases), encoding="utf-8")
    optimized_csv_path.write_text(test_cases_to_csv(artifacts.optimized_test_cases), encoding="utf-8")
    xlsx_path.write_bytes(artifacts_to_excel_bytes(artifacts))
    return {"json": json_path, "csv": csv_path, "optimized_csv": optimized_csv_path, "xlsx": xlsx_path}


def _flatten_test_case(case: TestCase) -> dict[str, Any]:
    data = case.to_dict()
    data["coverage_item_ids"] = "; ".join(case.coverage_item_ids)
    data["preconditions"] = " | ".join(case.preconditions)
    data["steps"] = " | ".join(case.steps)
    data["test_data"] = json.dumps(case.test_data, ensure_ascii=False)
    data["skill_ids"] = "; ".join(case.skill_ids)
    return data


def _flatten_mapping(row: dict[str, Any]) -> dict[str, Any]:
    flattened: dict[str, Any] = {}
    for key, value in row.items():
        if isinstance(value, list):
            flattened[key] = "; ".join(str(item) for item in value)
        elif isinstance(value, dict):
            flattened[key] = json.dumps(value, ensure_ascii=False)
        else:
            flattened[key] = value
    return flattened


test_cases_to_csv.__test__ = False
