from __future__ import annotations

import tempfile
from pathlib import Path

from flask import Flask, jsonify, request

from autotestdesign.models import RequirementInput
from autotestdesign.coverage_generation import generate_coverage_items_with_claude, identify_coverage_items_with_claude
from autotestdesign.document_generation import (
    assemble_ieee829_document_with_claude,
    generate_test_design_specification_with_claude,
    generate_test_plan_with_claude,
)
from autotestdesign.detailed_test_generation import generate_detailed_test_cases_with_claude
from autotestdesign.black_box_generation import (
    generate_black_box_tests_from_requirements_with_claude,
    generate_black_box_tests_with_claude,
)
from autotestdesign.coverage_analysis import analyze_coverage_with_claude
from autotestdesign.state_model_generation import generate_state_models_with_claude
from autotestdesign.test_oracle_generation import generate_test_oracles_with_claude
from autotestdesign.workflow_service import (
    analyze_test_results,
    build_detailed_solution_bundle,
    build_evidence_package,
    build_traceability_rows,
    generate_black_box_cases,
    generate_black_box_cases_from_requirements,
    generate_oracle_rows,
    generate_state_models_local,
    optimize_suite_rows,
    score_coverage_rows,
    score_requirement_rows,
    select_coverage_strategies,
)
from autotestdesign.remote_claude import (
    ask_current_workspace_via_claude,
    clone_github_project,
    deploy_local_project,
    list_remote_projects,
)
from autotestdesign.requirement_structuring import (
    import_requirements,
    preview_requirement_import,
    structure_requirement_content_with_claude,
    structure_requirements_with_claude,
)
from autotestdesign.risk_analysis import analyze_risks_with_claude
from autotestdesign.parser import parse_requirements
from autotestdesign.risk import score_requirement
from autotestdesign.runtime_config import current_remote_claude_config, ensure_remote_ready, load_env_files


LOADED_ENV_PATH = load_env_files()

app = Flask(__name__)


def require_remote_generation():
    config = current_remote_claude_config()
    try:
        ensure_remote_ready(config)
    except Exception as error:  # noqa: BLE001
        raise RuntimeError(
            "Claude Code remote generation is required. "
            "Configure AUTOTESTDESIGN_REMOTE_HOST, AUTOTESTDESIGN_REMOTE_USER, "
            "AUTOTESTDESIGN_REMOTE_PASSWORD, and AUTOTESTDESIGN_REMOTE_MODEL first."
        ) from error
    return config


def remote_generation_error_response(error):
    return jsonify(
        {
            "ok": False,
            "error": str(error),
            "provider": {
                "mode": "remote-claude",
                "required": True,
                "remote_called": False,
            },
        }
    ), 400


@app.after_request
def add_cors_headers(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    return response


@app.route("/api/status", methods=["GET", "OPTIONS"])
def api_status():
    if request.method == "OPTIONS":
        return ("", 204)
    config = current_remote_claude_config()
    return jsonify(
        {
            "configured": config.is_configured(),
            "env_path": str(LOADED_ENV_PATH) if LOADED_ENV_PATH else None,
            "server": {
                "host": config.host,
                "user": config.user,
                "model": config.model,
                "remote_workdir": config.remote_workdir,
                "remote_projects_dir": config.remote_projects_dir,
            },
        }
    )


@app.route("/api/projects/upload", methods=["POST", "OPTIONS"])
def api_upload_project():
    if request.method == "OPTIONS":
        return ("", 204)
    config = current_remote_claude_config()
    ensure_remote_ready(config)

    uploaded_files = request.files.getlist("files")
    if not uploaded_files:
        return jsonify({"ok": False, "error": "No files were received."}), 400

    with tempfile.TemporaryDirectory(prefix="autotestdesign-web-upload-") as temp_dir:
        temp_root = Path(temp_dir)
        root_name: str | None = None
        file_count = 0

        for storage in uploaded_files:
            relative_name = str(storage.filename or "").strip().replace("\\", "/").lstrip("/")
            if not relative_name:
                continue
            relative_path = Path(relative_name)
            if root_name is None:
                root_name = relative_path.parts[0]
            destination = temp_root / relative_path
            destination.parent.mkdir(parents=True, exist_ok=True)
            storage.save(destination)
            file_count += 1

        if not root_name or file_count == 0:
            return jsonify({"ok": False, "error": "The uploaded directory is empty or the directory structure could not be recognized."}), 400

        deployment = deploy_local_project(config, temp_root / root_name)
        return jsonify({"ok": True, "deployment": deployment})


@app.route("/api/projects", methods=["GET", "OPTIONS"])
def api_list_projects():
    if request.method == "OPTIONS":
        return ("", 204)
    config = current_remote_claude_config()
    ensure_remote_ready(config)
    return jsonify({"ok": True, "projects": list_remote_projects(config)})


@app.route("/api/projects/clone", methods=["POST", "OPTIONS"])
def api_clone_project():
    if request.method == "OPTIONS":
        return ("", 204)
    config = current_remote_claude_config()
    ensure_remote_ready(config)

    payload = request.get_json(silent=True) or {}
    repo_url = str(payload.get("repo_url", "")).strip()
    if not repo_url:
        return jsonify({"ok": False, "error": "GitHub repository URL cannot be empty."}), 400

    deployment = clone_github_project(config, repo_url)
    return jsonify({"ok": True, "deployment": deployment})


@app.route("/api/workspace/probe", methods=["POST", "OPTIONS"])
def api_probe_workspace():
    if request.method == "OPTIONS":
        return ("", 204)
    config = current_remote_claude_config()
    ensure_remote_ready(config)

    payload = request.get_json(silent=True) or {}
    remote_project_dir = str(payload.get("remote_project_dir", "")).strip()
    if not remote_project_dir:
        return jsonify({"ok": False, "error": "Please select a remote project workspace first."}), 400

    output = ask_current_workspace_via_claude(config, remote_project_dir)
    return jsonify({"ok": True, "output": output})


@app.route("/api/requirements/import", methods=["POST", "OPTIONS"])
def api_import_requirements():
    if request.method == "OPTIONS":
        return ("", 204)

    payload = request.get_json(silent=True) or {}
    source_type = str(payload.get("source_type", "")).strip()
    content = str(payload.get("content", ""))
    module = str(payload.get("module", "General")).strip() or "General"

    try:
        preview = preview_requirement_import(source_type, content, module=module)
    except Exception as error:  # noqa: BLE001
        return jsonify({"ok": False, "error": str(error)}), 400
    return jsonify({"ok": True, **preview})


@app.route("/api/requirements/structure", methods=["POST", "OPTIONS"])
def api_structure_requirements():
    if request.method == "OPTIONS":
        return ("", 204)

    payload = request.get_json(silent=True) or {}

    requirements_payload = payload.get("requirements", [])
    source_type = str(payload.get("source_type", "")).strip()
    content = str(payload.get("content", ""))
    module = str(payload.get("module", "General")).strip() or "General"
    remote_workdir = str(payload.get("remote_workdir", "")).strip() or None
    try:
        config = require_remote_generation()
    except Exception as error:  # noqa: BLE001
        return remote_generation_error_response(error)

    if source_type and content.strip():
        try:
            result = structure_requirement_content_with_claude(
                source_type=source_type,
                content=content,
                module=module,
                config=config,
                remote_workdir=remote_workdir,
                regeneration_context=_regeneration_context(payload),
            )
        except Exception as error:  # noqa: BLE001
            return jsonify({"ok": False, "error": str(error)}), 400
        return jsonify({"ok": True, **result})

    if not isinstance(requirements_payload, list) or not requirements_payload:
        return jsonify({"ok": False, "error": "Please provide requirement content first."}), 400

    requirements: list[RequirementInput] = []
    for index, item in enumerate(requirements_payload, start=1):
        if not isinstance(item, dict):
            continue
        raw_text = str(item.get("raw_text", "")).strip()
        if not raw_text:
            continue
        title = str(item.get("title", "")).strip() or raw_text[:80]
        requirements.append(
            RequirementInput(
                requirement_id=str(item.get("requirement_id", "")).strip() or f"REQ-{index:03d}",
                module=str(item.get("module", "General")).strip() or "General",
                title=title,
                raw_text=raw_text,
                source=str(item.get("source", "manual")).strip() or "manual",
            )
        )

    if not requirements:
        return jsonify({"ok": False, "error": "The import result is empty, so requirement structuring cannot continue."}), 400

    try:
        result = structure_requirements_with_claude(
            requirements,
            config,
            remote_workdir=remote_workdir,
            regeneration_context=_regeneration_context(payload),
        )
    except Exception as error:  # noqa: BLE001
        return remote_generation_error_response(error)
    return jsonify({"ok": True, **result})


@app.route("/api/requirements/local-structure", methods=["POST", "OPTIONS"])
def api_structure_requirements_locally():
    if request.method == "OPTIONS":
        return ("", 204)

    payload = request.get_json(silent=True) or {}
    source_type = str(payload.get("source_type", "")).strip() or "manual"
    content = str(payload.get("content", ""))
    module = str(payload.get("module", "General")).strip() or "General"

    try:
        requirements = import_requirements(source_type, content, module=module)
        parsed_requirements = parse_requirements(requirements)
    except Exception as error:  # noqa: BLE001
        return jsonify({"ok": False, "error": str(error)}), 400

    structured_rows: list[dict] = []
    coverage_items: list[dict] = []
    for structured in parsed_requirements:
        requirement = structured.requirement
        risk = score_requirement(requirement)
        input_fields = [
            item.name
            for item in structured.coverage_items
            if item.item_type in {"Input Field", "Equivalence Partition"}
        ]
        data_ranges = [
            item.data_range
            for item in structured.coverage_items
            if item.data_range
        ]
        conditions = [
            item.description
            for item in structured.coverage_items
            if item.item_type == "Condition"
        ]
        expected_actions = [
            item.description
            for item in structured.coverage_items
            if item.item_type == "Expected Action"
        ]
        structured_rows.append(
            {
                "requirement_id": requirement.requirement_id,
                "requirement": requirement.raw_text,
                "expected_action": " | ".join(expected_actions) or "system performs the stated observable behavior",
                "id": requirement.requirement_id,
                "requirement_description": requirement.raw_text,
                "input_fields": " | ".join(dict.fromkeys(input_fields)) or "request/session/content parameters",
                "data_ranges": " | ".join(dict.fromkeys(data_ranges)) or "valid, invalid, empty, malformed",
                "conditions": " | ".join(conditions) or "main success and rejection conditions",
                "expected_actions": " | ".join(expected_actions) or "system performs the stated observable behavior",
                "risk_id": f"R-{requirement.requirement_id}",
                "risk_score": int(round(risk.total_score)),
                "test_priority": risk.priority,
                "risk_category": risk.risk_category,
                "risk_rationale": risk.rationale,
                "residual_risk": risk.residual_risk,
            }
        )
        for coverage in structured.coverage_items:
            coverage_items.append(
                {
                    "id": coverage.item_id,
                    "requirement_id": coverage.requirement_id,
                    "risk_id": coverage.risk_id or f"R-{coverage.requirement_id}",
                    "test_point": coverage.description,
                    "coverage_dimension": coverage.item_type,
                    "risk_score": coverage.risk_score,
                    "suggested_test_method": coverage.coverage_criterion or "Equivalence Partitioning",
                    "test_priority": "High" if coverage.risk_score >= 75 else "Medium" if coverage.risk_score >= 40 else "Low",
                    "coverage_status": "Uncovered",
                    "linked_test_cases": [],
                    "coverage_criterion": coverage.coverage_criterion or "Equivalence Partitioning",
                    "target_coverage_level": coverage.target_coverage_level or "At least one generated test case covers this item.",
                    "parent_item_id": coverage.parent_item_id,
                    "rationale": coverage.rationale,
                }
            )

    return jsonify(
        {
            "ok": True,
            "structured_requirements": structured_rows,
            "coverage_items": coverage_items,
            "provider": {"mode": "local-deterministic", "reason": "Remote model unavailable or not required for local fallback."},
        }
    )


@app.route("/api/coverage/generate", methods=["POST", "OPTIONS"])
def api_generate_coverage():
    if request.method == "OPTIONS":
        return ("", 204)
    payload = request.get_json(silent=True) or {}

    structured_requirements = payload.get("structured_requirements", [])
    risk_analysis = payload.get("risk_analysis", [])
    remote_workdir = str(payload.get("remote_workdir", "")).strip() or None

    if not isinstance(structured_requirements, list) or not structured_requirements:
        return jsonify({"ok": False, "error": "Please complete requirement structuring first."}), 400

    try:
        config = require_remote_generation()
        result = generate_coverage_items_with_claude(
            structured_requirements=structured_requirements,
            risk_analysis=risk_analysis if isinstance(risk_analysis, list) else [],
            config=config,
            remote_workdir=remote_workdir,
            regeneration_context=_regeneration_context(payload),
        )
    except Exception as error:  # noqa: BLE001
        return remote_generation_error_response(error)
    return jsonify({"ok": True, **result})


@app.route("/api/requirements/risk", methods=["POST", "OPTIONS"])
def api_score_requirement_risk():
    if request.method == "OPTIONS":
        return ("", 204)

    payload = request.get_json(silent=True) or {}
    structured_requirements = payload.get("structured_requirements", [])
    if not isinstance(structured_requirements, list) or not structured_requirements:
        return jsonify({"ok": False, "error": "Please provide structured requirements first."}), 400
    return jsonify({"ok": True, "requirement_risk_scores": score_requirement_rows(structured_requirements)})


@app.route("/api/risk/analyze", methods=["POST", "OPTIONS"])
def api_analyze_requirement_risk():
    if request.method == "OPTIONS":
        return ("", 204)

    payload = request.get_json(silent=True) or {}
    structured_requirements = payload.get("structured_requirements", [])
    remote_workdir = str(payload.get("remote_workdir", "")).strip() or None
    if not isinstance(structured_requirements, list) or not structured_requirements:
        return jsonify({"ok": False, "error": "Please complete requirement structuring first."}), 400

    try:
        config = require_remote_generation()
        result = analyze_risks_with_claude(
            structured_requirements=structured_requirements,
            config=config,
            remote_workdir=remote_workdir,
            regeneration_context=_regeneration_context(payload),
        )
    except Exception as error:  # noqa: BLE001
        return remote_generation_error_response(error)
    return jsonify({"ok": True, **result})


@app.route("/api/coverage/identify", methods=["POST", "OPTIONS"])
def api_identify_coverage_items():
    if request.method == "OPTIONS":
        return ("", 204)

    payload = request.get_json(silent=True) or {}
    black_box_test_cases = payload.get("black_box_test_cases", [])
    structured_requirements = payload.get("structured_requirements", [])
    risk_analysis = payload.get("risk_analysis", [])
    if not isinstance(black_box_test_cases, list) or not black_box_test_cases:
        return jsonify({"ok": False, "error": "Please provide black-box test cases first."}), 400
    try:
        config = require_remote_generation()
        result = identify_coverage_items_with_claude(
            black_box_test_cases=black_box_test_cases,
            structured_requirements=structured_requirements if isinstance(structured_requirements, list) else [],
            risk_analysis=risk_analysis if isinstance(risk_analysis, list) else [],
            config=config,
            remote_workdir=str(payload.get("remote_workdir", "")).strip() or None,
            regeneration_context=_regeneration_context(payload),
        )
    except Exception as error:  # noqa: BLE001
        return remote_generation_error_response(error)
    return jsonify({"ok": True, **result})


@app.route("/api/coverage/risk", methods=["POST", "OPTIONS"])
def api_score_coverage_risk():
    if request.method == "OPTIONS":
        return ("", 204)

    payload = request.get_json(silent=True) or {}
    coverage_items = payload.get("coverage_strategies") or payload.get("coverage_items", [])
    if not isinstance(coverage_items, list) or not coverage_items:
        return jsonify({"ok": False, "error": "Please provide coverage items first."}), 400
    return jsonify({"ok": True, "coverage_risk_scores": score_coverage_rows(coverage_items)})


@app.route("/api/coverage/strategies", methods=["POST", "OPTIONS"])
def api_select_coverage_strategies():
    if request.method == "OPTIONS":
        return ("", 204)

    payload = request.get_json(silent=True) or {}
    coverage_items = payload.get("coverage_strategies") or payload.get("coverage_items", [])
    if not isinstance(coverage_items, list) or not coverage_items:
        return jsonify({"ok": False, "error": "Please provide coverage items first."}), 400
    return jsonify({"ok": True, "coverage_strategies": select_coverage_strategies(coverage_items)})


@app.route("/api/technique/assign", methods=["POST", "OPTIONS"])
def api_assign_techniques():
    if request.method == "OPTIONS":
        return ("", 204)
    config = current_remote_claude_config()
    ensure_remote_ready(config)

    payload = request.get_json(silent=True) or {}
    coverage_items = payload.get("coverage_strategies") or payload.get("coverage_items", [])
    remote_workdir = str(payload.get("remote_workdir", "")).strip() or None

    if not isinstance(coverage_items, list) or not coverage_items:
        return jsonify({"ok": False, "error": "Please complete requirement structuring first."}), 400

    try:
        from autotestdesign.technique_assignment import assign_techniques_with_claude
        result = assign_techniques_with_claude(
            coverage_items=coverage_items,
            config=config,
            remote_workdir=remote_workdir,
            regeneration_context=_regeneration_context(payload),
        )
    except Exception as error:  # noqa: BLE001
        return jsonify({"ok": False, "error": str(error)}), 400
    return jsonify({"ok": True, **result})


@app.route("/api/black-box/generate", methods=["POST", "OPTIONS"])
def api_generate_black_box():
    if request.method == "OPTIONS":
        return ("", 204)

    payload = request.get_json(silent=True) or {}
    structured_requirements = payload.get("structured_requirements", [])
    risk_analysis = payload.get("risk_analysis", [])
    coverage_items = payload.get("coverage_strategies") or payload.get("coverage_items", [])
    remote_workdir = str(payload.get("remote_workdir", "")).strip() or None

    if not isinstance(structured_requirements, list) or not structured_requirements:
        if isinstance(coverage_items, list) and coverage_items:
            try:
                config = require_remote_generation()
                result = generate_black_box_tests_with_claude(
                    coverage_items=coverage_items,
                    config=config,
                    remote_workdir=remote_workdir,
                    regeneration_context=_regeneration_context(payload),
                )
            except Exception as error:  # noqa: BLE001
                return remote_generation_error_response(error)
            return jsonify({"ok": True, **result})
        return jsonify({"ok": False, "error": "Please complete requirement structuring first."}), 400

    try:
        config = require_remote_generation()
        result = generate_black_box_tests_from_requirements_with_claude(
            structured_requirements=structured_requirements,
            risk_analysis=risk_analysis if isinstance(risk_analysis, list) else [],
            config=config,
            remote_workdir=remote_workdir,
            regeneration_context=_regeneration_context(payload),
        )
    except Exception as error:  # noqa: BLE001
        return remote_generation_error_response(error)
    return jsonify({"ok": True, **result})


@app.route("/api/black-box/local-generate", methods=["POST", "OPTIONS"])
def api_generate_black_box_local():
    if request.method == "OPTIONS":
        return ("", 204)

    payload = request.get_json(silent=True) or {}
    structured_requirements = payload.get("structured_requirements", [])
    risk_analysis = payload.get("risk_analysis", [])
    coverage_items = payload.get("coverage_strategies") or payload.get("coverage_items", [])
    if isinstance(structured_requirements, list) and structured_requirements:
        return jsonify(
            {
                "ok": True,
                "black_box_test_cases": generate_black_box_cases_from_requirements(
                    structured_requirements,
                    risk_analysis if isinstance(risk_analysis, list) else [],
                ),
            }
        )
    if not isinstance(coverage_items, list) or not coverage_items:
        return jsonify({"ok": False, "error": "Please provide structured requirements first."}), 400
    return jsonify({"ok": True, "black_box_test_cases": generate_black_box_cases(coverage_items)})


@app.route("/api/detailed-tests/generate", methods=["POST", "OPTIONS"])
def api_generate_detailed_tests():
    if request.method == "OPTIONS":
        return ("", 204)

    payload = request.get_json(silent=True) or {}
    mode = str(payload.get("mode", "solution1")).strip() or "solution1"
    include_all_solutions = _truthy(payload.get("include_all_solutions"))

    black_box_test_cases = payload.get("black_box_test_cases", [])
    coverage_items = payload.get("coverage_items", [])
    coverage_mappings = payload.get("coverage_mappings", []) if isinstance(payload.get("coverage_mappings", []), list) else []
    if not isinstance(black_box_test_cases, list) or not black_box_test_cases:
        return jsonify({"ok": False, "error": "Please provide black-box test cases first."}), 400
    if not isinstance(coverage_items, list) or not coverage_items:
        return jsonify({"ok": False, "error": "Please provide coverage items first."}), 400
    try:
        config = require_remote_generation()
        result = generate_detailed_test_cases_with_claude(
            black_box_test_cases=black_box_test_cases,
            coverage_items=coverage_items,
            coverage_mappings=coverage_mappings,
            mode=mode,
            include_all_solutions=include_all_solutions,
            config=config,
            remote_workdir=str(payload.get("remote_workdir", "")).strip() or None,
            regeneration_context=_regeneration_context(payload),
        )
    except Exception as error:  # noqa: BLE001
        return remote_generation_error_response(error)
    if include_all_solutions and not result.get("all_solutions"):
        bundle = build_detailed_solution_bundle(
            black_box_test_cases,
            coverage_items,
            coverage_mappings=coverage_mappings,
            selected_mode=mode,
        )
        result = {**result, **bundle}
    return jsonify({"ok": True, **result})


@app.route("/api/state-model/generate", methods=["POST", "OPTIONS"])
def api_generate_state_model():
    if request.method == "OPTIONS":
        return ("", 204)
    payload = request.get_json(silent=True) or {}
    structured_requirements = payload.get("structured_requirements", [])
    coverage_criterion = str(payload.get("coverage_criterion", "")).strip() or "All-State Coverage"
    remote_workdir = str(payload.get("remote_workdir", "")).strip() or None

    if not isinstance(structured_requirements, list) or not structured_requirements:
        return jsonify({"ok": False, "error": "Please prepare structured requirement results first."}), 400
    if not remote_workdir:
        return jsonify({"ok": False, "error": "Please select a code workspace first."}), 400

    try:
        config = require_remote_generation()
        result = generate_state_models_with_claude(
            structured_requirements=structured_requirements,
            coverage_criterion=coverage_criterion,
            config=config,
            remote_workdir=remote_workdir,
        )
    except Exception as error:  # noqa: BLE001
        return remote_generation_error_response(error)
    return jsonify({"ok": True, **result})


@app.route("/api/state-model/local-generate", methods=["POST", "OPTIONS"])
def api_generate_state_model_local():
    if request.method == "OPTIONS":
        return ("", 204)

    payload = request.get_json(silent=True) or {}
    structured_requirements = payload.get("structured_requirements", [])
    coverage_items = payload.get("coverage_items", [])
    coverage_criterion = str(payload.get("coverage_criterion", "")).strip() or "All-State Coverage"
    if not isinstance(structured_requirements, list) or not structured_requirements:
        return jsonify({"ok": False, "error": "Please provide structured requirements first."}), 400
    return jsonify(
        {
            "ok": True,
            "state_test_models": generate_state_models_local(
                structured_requirements,
                coverage_items if isinstance(coverage_items, list) else [],
                coverage_criterion,
            ),
        }
    )


@app.route("/api/oracle/generate", methods=["POST", "OPTIONS"])
def api_generate_test_oracles():
    if request.method == "OPTIONS":
        return ("", 204)
    payload = request.get_json(silent=True) or {}

    structured_requirements = payload.get("structured_requirements", [])
    coverage_items = payload.get("coverage_items", [])
    black_box_test_cases = payload.get("black_box_test_cases", [])
    state_test_models = payload.get("state_test_models", [])
    remote_workdir = str(payload.get("remote_workdir", "")).strip() or None

    if not isinstance(structured_requirements, list) or not structured_requirements:
        return jsonify({"ok": False, "error": "Please prepare structured requirement results first."}), 400
    if not isinstance(black_box_test_cases, list) or not black_box_test_cases:
        return jsonify({"ok": False, "error": "Please prepare black-box test cases first."}), 400

    try:
        config = require_remote_generation()
        result = generate_test_oracles_with_claude(
            structured_requirements=structured_requirements,
            coverage_items=coverage_items if isinstance(coverage_items, list) else [],
            black_box_test_cases=black_box_test_cases,
            state_test_models=state_test_models if isinstance(state_test_models, list) else [],
            config=config,
            remote_workdir=remote_workdir,
        )
    except Exception as error:  # noqa: BLE001
        return remote_generation_error_response(error)
    return jsonify({"ok": True, **result})


@app.route("/api/oracle/local-generate", methods=["POST", "OPTIONS"])
def api_generate_test_oracles_local():
    if request.method == "OPTIONS":
        return ("", 204)

    payload = request.get_json(silent=True) or {}
    black_box_test_cases = payload.get("black_box_test_cases", [])
    if not isinstance(black_box_test_cases, list) or not black_box_test_cases:
        return jsonify({"ok": False, "error": "Please provide black-box test cases first."}), 400
    return jsonify({"ok": True, "test_oracles": generate_oracle_rows(black_box_test_cases)})


@app.route("/api/coverage/analyze", methods=["POST", "OPTIONS"])
def api_analyze_coverage():
    if request.method == "OPTIONS":
        return ("", 204)

    payload = request.get_json(silent=True) or {}
    coverage_items = payload.get("coverage_items", [])
    black_box_test_cases = payload.get("black_box_test_cases", [])
    state_test_sequences = payload.get("state_test_sequences", [])
    remote_workdir = str(payload.get("remote_workdir", "")).strip() or None

    if not isinstance(coverage_items, list) or not coverage_items:
        return jsonify({"ok": False, "error": "Please prepare coverage item results first."}), 400

    try:
        config = require_remote_generation()
        result = analyze_coverage_with_claude(
            coverage_items=coverage_items,
            black_box_test_cases=black_box_test_cases if isinstance(black_box_test_cases, list) else [],
            state_test_sequences=state_test_sequences if isinstance(state_test_sequences, list) else [],
            white_box_test_artifacts=[],
            config=config,
            remote_workdir=remote_workdir,
        )
    except Exception as error:  # noqa: BLE001
        return remote_generation_error_response(error)
    return jsonify({"ok": True, **result})


@app.route("/api/result/analyze", methods=["POST", "OPTIONS"])
def api_analyze_test_results():
    if request.method == "OPTIONS":
        return ("", 204)

    payload = request.get_json(silent=True) or {}
    coverage_items = payload.get("coverage_items", [])
    detailed_test_cases = payload.get("detailed_test_cases", [])
    black_box_test_cases = payload.get("black_box_test_cases", [])
    coverage_mappings = payload.get("coverage_mappings", [])
    if not isinstance(coverage_items, list) or not coverage_items:
        return jsonify({"ok": False, "error": "Please prepare coverage items first."}), 400
    if not isinstance(detailed_test_cases, list) or not detailed_test_cases:
        return jsonify({"ok": False, "error": "Please generate detailed test cases first."}), 400
    result = analyze_test_results(
        coverage_items=coverage_items,
        detailed_test_cases=detailed_test_cases,
        black_box_test_cases=black_box_test_cases if isinstance(black_box_test_cases, list) else [],
        coverage_mappings=coverage_mappings if isinstance(coverage_mappings, list) else [],
    )
    return jsonify({"ok": True, "result_analysis": result, **result})


@app.route("/api/test-plan/generate", methods=["POST", "OPTIONS"])
def api_generate_test_plan():
    if request.method == "OPTIONS":
        return ("", 204)

    payload = request.get_json(silent=True) or {}
    structured_requirements = payload.get("structured_requirements", [])
    risk_analysis = payload.get("risk_analysis") or payload.get("risk_register") or []
    target_module = str(payload.get("target_module") or payload.get("module") or "General").strip() or "General"
    designer_intent = str(payload.get("designer_intent") or "").strip()
    raw_requirements = str(payload.get("raw_requirements") or payload.get("content") or "").strip()
    selected_techniques = payload.get("selected_techniques", [])
    detailed_case_strategy = str(payload.get("detailed_case_strategy") or "solution1").strip() or "solution1"
    language = str(payload.get("language") or "en-US").strip() or "en-US"
    remote_workdir = str(payload.get("remote_workdir", "")).strip() or None

    if not isinstance(structured_requirements, list) or not structured_requirements:
        return jsonify({"ok": False, "error": "Please provide structured requirements before generating the Test Plan."}), 400
    if not isinstance(risk_analysis, list) or not risk_analysis:
        return jsonify({"ok": False, "error": "Please provide risk analysis before generating the Test Plan."}), 400
    if not isinstance(selected_techniques, list):
        selected_techniques = []

    try:
        config = require_remote_generation()
        result = generate_test_plan_with_claude(
            structured_requirements=structured_requirements,
            risk_analysis=risk_analysis,
            config=config,
            target_module=target_module,
            designer_intent=designer_intent,
            raw_requirements=raw_requirements,
            selected_techniques=selected_techniques,
            detailed_case_strategy=detailed_case_strategy,
            language=language,
            remote_workdir=remote_workdir,
            regeneration_context=_regeneration_context(payload),
        )
    except Exception as error:  # noqa: BLE001
        return remote_generation_error_response(error)
    return jsonify({"ok": True, **result})


@app.route("/api/test-design/generate", methods=["POST", "OPTIONS"])
def api_generate_test_design():
    if request.method == "OPTIONS":
        return ("", 204)

    payload = request.get_json(silent=True) or {}
    structured_requirements = payload.get("structured_requirements", [])
    risk_analysis = payload.get("risk_analysis") or payload.get("risk_register") or []
    coverage_items = payload.get("coverage_items", [])
    coverage_mappings = payload.get("coverage_mappings", [])
    detailed_test_cases = payload.get("detailed_test_cases", [])
    all_detailed_solutions = payload.get("all_detailed_solutions") or payload.get("all_solutions") or {}
    solution_summary = payload.get("solution_summary", [])
    target_module = str(payload.get("target_module") or payload.get("module") or "General").strip() or "General"
    designer_intent = str(payload.get("designer_intent") or "").strip()
    selected_techniques = payload.get("selected_techniques", [])
    detailed_case_strategy = str(payload.get("detailed_case_strategy") or "solution1").strip() or "solution1"
    language = str(payload.get("language") or "en-US").strip() or "en-US"
    remote_workdir = str(payload.get("remote_workdir", "")).strip() or None

    if not isinstance(structured_requirements, list) or not structured_requirements:
        return jsonify({"ok": False, "error": "Please provide structured requirements first."}), 400
    if not isinstance(risk_analysis, list) or not risk_analysis:
        return jsonify({"ok": False, "error": "Please provide risk analysis before generating the Overview Design."}), 400
    if not isinstance(coverage_items, list):
        coverage_items = []
    if not isinstance(coverage_mappings, list):
        coverage_mappings = []
    if not isinstance(detailed_test_cases, list):
        detailed_test_cases = []
    if not isinstance(all_detailed_solutions, dict):
        all_detailed_solutions = {}
    if not isinstance(solution_summary, list):
        solution_summary = []
    if not isinstance(selected_techniques, list):
        selected_techniques = []

    try:
        config = require_remote_generation()
        result = generate_test_design_specification_with_claude(
            structured_requirements=structured_requirements,
            risk_analysis=risk_analysis,
            coverage_items=coverage_items,
            coverage_mappings=coverage_mappings,
            detailed_test_cases=detailed_test_cases,
            all_detailed_solutions=all_detailed_solutions,
            solution_summary=solution_summary,
            config=config,
            target_module=target_module,
            designer_intent=designer_intent,
            selected_techniques=selected_techniques,
            detailed_case_strategy=detailed_case_strategy,
            language=language,
            remote_workdir=remote_workdir,
            regeneration_context=_regeneration_context(payload),
        )
    except Exception as error:  # noqa: BLE001
        return remote_generation_error_response(error)
    return jsonify({"ok": True, **result})


@app.route("/api/document/ieee829/generate", methods=["POST", "OPTIONS"])
def api_generate_ieee829_document():
    if request.method == "OPTIONS":
        return ("", 204)

    payload = request.get_json(silent=True) or {}
    structured_requirements = payload.get("structured_requirements", [])
    risk_analysis = payload.get("risk_analysis") or payload.get("risk_register") or []
    black_box_test_cases = payload.get("black_box_test_cases", [])
    coverage_items = payload.get("coverage_items", [])
    coverage_mappings = payload.get("coverage_mappings", [])
    detailed_test_cases = payload.get("detailed_test_cases", [])
    all_detailed_solutions = payload.get("all_detailed_solutions") or payload.get("all_solutions") or {}
    solution_summary = payload.get("solution_summary", [])
    result_analysis = payload.get("result_analysis") if isinstance(payload.get("result_analysis"), dict) else {}
    test_plan = payload.get("test_plan") if isinstance(payload.get("test_plan"), dict) else {}
    test_design_specification = payload.get("test_design_specification") if isinstance(payload.get("test_design_specification"), dict) else {}
    target_module = str(payload.get("target_module") or payload.get("module") or "General").strip() or "General"
    designer_intent = str(payload.get("designer_intent") or "").strip()
    raw_requirements = str(payload.get("raw_requirements") or payload.get("content") or "").strip()
    selected_techniques = payload.get("selected_techniques", [])
    detailed_case_strategy = str(payload.get("detailed_case_strategy") or "solution1").strip() or "solution1"
    language = str(payload.get("language") or "en-US").strip() or "en-US"
    remote_workdir = str(payload.get("remote_workdir", "")).strip() or None

    if not isinstance(structured_requirements, list) or not structured_requirements:
        return jsonify({"ok": False, "error": "Please provide structured requirements first."}), 400
    if not isinstance(risk_analysis, list) or not risk_analysis:
        return jsonify({"ok": False, "error": "Please provide risk analysis before assembling the integrated document."}), 400
    if not isinstance(black_box_test_cases, list):
        black_box_test_cases = []
    if not isinstance(coverage_items, list):
        coverage_items = []
    if not isinstance(coverage_mappings, list):
        coverage_mappings = []
    if not isinstance(detailed_test_cases, list):
        detailed_test_cases = []
    if not isinstance(all_detailed_solutions, dict):
        all_detailed_solutions = {}
    if not isinstance(solution_summary, list):
        solution_summary = []
    if not isinstance(selected_techniques, list):
        selected_techniques = []

    try:
        config = require_remote_generation()
        if not result_analysis and coverage_items:
            result_analysis = analyze_test_results(
                coverage_items=coverage_items,
                detailed_test_cases=detailed_test_cases,
                black_box_test_cases=black_box_test_cases,
                coverage_mappings=coverage_mappings,
            )
        test_plan_payload = generate_test_plan_with_claude(
            structured_requirements=structured_requirements,
            risk_analysis=risk_analysis,
            config=config,
            target_module=target_module,
            designer_intent=designer_intent,
            raw_requirements=raw_requirements,
            selected_techniques=selected_techniques,
            detailed_case_strategy=detailed_case_strategy,
            language=language,
            remote_workdir=remote_workdir,
        )
        test_plan = test_plan_payload["test_plan"]
        test_design_payload = generate_test_design_specification_with_claude(
            structured_requirements=structured_requirements,
            risk_analysis=risk_analysis,
            coverage_items=coverage_items,
            coverage_mappings=coverage_mappings,
            detailed_test_cases=detailed_test_cases,
            all_detailed_solutions=all_detailed_solutions,
            solution_summary=solution_summary,
            config=config,
            target_module=target_module,
            designer_intent=designer_intent,
            selected_techniques=selected_techniques,
            detailed_case_strategy=detailed_case_strategy,
            language=language,
            remote_workdir=remote_workdir,
        )
        test_design_specification = test_design_payload["test_design_specification"]
        result = assemble_ieee829_document_with_claude(
            test_plan=test_plan,
            test_design_specification=test_design_specification,
            structured_requirements=structured_requirements,
            risk_analysis=risk_analysis,
            black_box_test_cases=black_box_test_cases,
            coverage_items=coverage_items,
            coverage_mappings=coverage_mappings,
            detailed_test_cases=detailed_test_cases,
            all_detailed_solutions=all_detailed_solutions,
            solution_summary=solution_summary,
            result_analysis=result_analysis,
            config=config,
            target_module=target_module,
            language=language,
            remote_workdir=remote_workdir,
            regeneration_context=_regeneration_context(payload),
        )
        result = {"test_plan": test_plan, "test_design_specification": test_design_specification, **result}
    except Exception as error:  # noqa: BLE001
        return remote_generation_error_response(error)
    return jsonify({"ok": True, **result})


@app.route("/api/improvement/suggest", methods=["POST", "OPTIONS"])
def api_suggest_improvements():
    if request.method == "OPTIONS":
        return ("", 204)

    payload = request.get_json(silent=True) or {}
    coverage_gaps = payload.get("coverage_gaps", [])
    traceability_rows = payload.get("traceability_rows", [])
    improvements = _build_improvement_table_rows(
        coverage_gaps if isinstance(coverage_gaps, list) else [],
        traceability_rows if isinstance(traceability_rows, list) else [],
    )
    return jsonify({"ok": True, "improvements": improvements})


@app.route("/api/traceability/build", methods=["POST", "OPTIONS"])
def api_build_traceability():
    if request.method == "OPTIONS":
        return ("", 204)

    payload = request.get_json(silent=True) or {}
    return jsonify(
        {
            "ok": True,
            "traceability_rows": build_traceability_rows(
                payload.get("coverage_items", []),
                payload.get("black_box_test_cases", []),
                payload.get("state_test_sequences", []),
            ),
        }
    )


@app.route("/api/suite/optimize", methods=["POST", "OPTIONS"])
def api_optimize_suite():
    if request.method == "OPTIONS":
        return ("", 204)

    payload = request.get_json(silent=True) or {}
    optimized_suite = optimize_suite_rows(
        payload.get("black_box_test_cases", []),
        payload.get("state_generated_test_cases", []),
        payload.get("state_test_sequences", []),
    )
    return jsonify({"ok": True, "optimized_suite": optimized_suite})


@app.route("/api/export/evidence-package", methods=["POST", "OPTIONS"])
def api_build_export_package():
    if request.method == "OPTIONS":
        return ("", 204)

    payload = request.get_json(silent=True) or {}
    return jsonify({"ok": True, "evidence_package": build_evidence_package(payload)})


@app.route("/", methods=["GET"])
def api_root():
    return jsonify(
        {
            "service": "AutoTestDesign Workspace API",
            "status": "ok",
            "frontend_dev_url": "http://127.0.0.1:5173",
            "message": "This is the backend API. Open the frontend through the Vite development server.",
        }
    )


def _build_improvement_table_rows(coverage_gaps, traceability_rows):
    rows = coverage_gaps or [
        row
        for row in traceability_rows
        if isinstance(row, dict)
        and str(row.get("coverage_status") or "").strip()
        and str(row.get("coverage_status") or "").strip() != "Covered"
    ]
    table_rows = []
    for index, row in enumerate(rows, start=1):
        if not isinstance(row, dict):
            continue
        coverage_id = str(row.get("coverage_id") or row.get("coverage_item_id") or f"CI-{index:03d}").strip()
        coverage_label = str(row.get("coverage_label") or "").strip()
        status = str(row.get("coverage_status") or "Uncovered").strip() or "Uncovered"
        method = str(row.get("method") or row.get("test_method") or row.get("technique") or "Selected technique").strip()
        evidence = str(row.get("coverage_item") or row.get("test_point") or row.get("evidence") or "Coverage item needs additional validation evidence.").strip()
        label_suffix = f" ({coverage_label})" if coverage_label else ""
        table_rows.append(
            {
                "coverage_item_id": coverage_id,
                "status": status,
                "evidence": f"{coverage_id}{label_suffix}: {evidence}",
                "suggested_action": (
                    f"Add a mapped detailed test case for {coverage_id} using {method}."
                    if status == "Uncovered"
                    else f"Review mapped tests for {coverage_id} and add missing assertions or test data where needed."
                ),
            }
        )
    return table_rows


def _truthy(value):
    return str(value or "").strip().lower() in {"1", "true", "yes", "on"}


def _regeneration_context(payload):
    value = payload.get("regeneration_context") if isinstance(payload, dict) else None
    return value if isinstance(value, dict) else None


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5002, debug=True)
