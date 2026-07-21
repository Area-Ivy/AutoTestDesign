from workspace_api import app


class _UnconfiguredRemote:
    def is_configured(self):
        return False


class _ConfiguredRemote:
    remote_workdir = "~/autotestdesign-workspace"

    def is_configured(self):
        return True


def test_status_endpoint_does_not_expose_removed_workflow_fields():
    response = app.test_client().get("/api/status")
    payload = response.get_json()
    removed_enabled_field = "static" + "_workflow_enabled"
    removed_workflow_field = "static" + "_workflow"

    assert response.status_code == 200
    assert removed_enabled_field not in payload
    assert removed_workflow_field not in payload


def test_removed_data_mode_flag_no_longer_provides_fallback_without_remote(monkeypatch):
    monkeypatch.setattr("workspace_api.current_remote_claude_config", lambda: _UnconfiguredRemote())
    removed_request_field = "use" + "_static" + "_data"

    response = app.test_client().post(
        "/api/requirements/structure",
        json={
            "source_type": "plain_text",
            "content": "FR-01 - Only authenticated users may access protected pages.",
            removed_request_field: True,
        },
    )
    payload = response.get_json()

    assert response.status_code == 400
    assert payload["provider"]["required"] is True
    assert "Claude Code remote generation is required" in payload["error"]
    assert "structured_requirements" not in payload


def test_risk_analyze_endpoint_returns_document_table(monkeypatch):
    monkeypatch.setattr("workspace_api.current_remote_claude_config", lambda: _ConfiguredRemote())
    monkeypatch.setattr(
        "workspace_api.analyze_risks_with_claude",
        lambda **kwargs: {
            "risk_analysis": [
                {
                    "risk_id": "QA-R-001",
                    "requirement": "QA-FR-01",
                    "area": "Authentication",
                    "risk_statement": "Anonymous users may access protected Q&A pages.",
                    "likelihood": 3,
                    "impact": 5,
                    "score": 15,
                    "priority": "High",
                    "design_response": "Use authentication checks.",
                }
            ],
            "provider": {"mode": "remote-claude"},
        },
    )

    response = app.test_client().post(
        "/api/risk/analyze",
        json={
            "structured_requirements": [
                {
                    "requirement_id": "QA-FR-01",
                    "requirement": "Anonymous users must be redirected before accessing Q&A pages.",
                    "input_fields": "session",
                    "conditions": "anonymous user requests protected page",
                    "expected_action": "redirect to login page",
                }
            ]
        },
    )

    assert response.status_code == 200
    payload = response.get_json()
    assert payload["ok"] is True
    row = payload["risk_analysis"][0]
    assert {
        "risk_id",
        "requirement",
        "area",
        "risk_statement",
        "likelihood",
        "impact",
        "score",
        "priority",
        "design_response",
    }.issubset(row)


def test_state_model_local_endpoint_defaults_and_accepts_coverage_criterion():
    client = app.test_client()
    structured_requirements = [
        {
            "requirement_id": "QA-FR-02",
            "requirement": "A logged-in user can post a question.",
            "conditions": "valid session and non-empty question",
            "expected_action": "question is saved",
        }
    ]

    default_response = client.post(
        "/api/state-model/local-generate",
        json={"structured_requirements": structured_requirements},
    )
    custom_response = client.post(
        "/api/state-model/local-generate",
        json={
            "structured_requirements": structured_requirements,
            "coverage_criterion": "Risk-Path Coverage",
        },
    )

    assert default_response.status_code == 200
    assert custom_response.status_code == 200
    assert default_response.get_json()["state_test_models"][0]["coverage_criterion"] == "All-State Coverage"
    assert custom_response.get_json()["state_test_models"][0]["coverage_criterion"] == "Risk-Path Coverage"


def test_new_black_box_coverage_detailed_result_endpoints(monkeypatch):
    monkeypatch.setattr("workspace_api.current_remote_claude_config", lambda: _ConfiguredRemote())
    remote_black_box_cases = [
        {
            "case_id": "TC-BB-001",
            "case_name": "Valid password class",
            "req": "FR-01",
            "risk": "R-001",
            "technique": "Equivalence Partitioning",
            "priority": "High",
            "input": "password length 12",
            "expected_result": "Password is accepted.",
        },
        {
            "case_id": "TC-BB-002",
            "case_name": "Password minimum boundary",
            "req": "FR-01",
            "risk": "R-001",
            "technique": "Boundary Value Analysis",
            "priority": "High",
            "input": "password length 8",
            "expected_result": "Password is accepted.",
        },
        {
            "case_id": "TC-BB-003",
            "case_name": "Password decision rule",
            "req": "FR-01",
            "risk": "R-001",
            "technique": "Decision Table Testing",
            "priority": "High",
            "input": "length valid and characters valid",
            "expected_result": "Password is accepted.",
        },
    ]
    remote_coverage_items = [
        {
            "coverage_id": "CI-001",
            "coverage_label": "EP-001",
            "coverage_item": "Valid password partition",
            "method": "Equivalence Partitioning",
            "requirement": "FR-01",
            "risk": "R-001",
            "source_test_case_ids": ["TC-BB-001"],
            "coverage_dimension": "Equivalence class",
            "coverage_status": "Covered",
        },
        {
            "coverage_id": "CI-002",
            "coverage_label": "BV-001",
            "coverage_item": "Minimum length boundary",
            "method": "Boundary Value Analysis",
            "requirement": "FR-01",
            "risk": "R-001",
            "source_test_case_ids": ["TC-BB-002"],
            "coverage_dimension": "Boundary",
            "coverage_status": "Covered",
        },
        {
            "coverage_id": "CI-003",
            "coverage_label": "DT-001",
            "coverage_item": "Length and character validity rule",
            "method": "Decision Table Testing",
            "requirement": "FR-01",
            "risk": "R-001",
            "source_test_case_ids": ["TC-BB-003"],
            "coverage_dimension": "Decision rule",
            "coverage_status": "Covered",
        },
    ]
    remote_mappings = [
        {
            "coverage_id": item["coverage_id"],
            "coverage_label": item["coverage_label"],
            "test_case_ids": item["source_test_case_ids"],
            "technique": item["method"],
            "coverage_status": "Covered",
        }
        for item in remote_coverage_items
    ]
    remote_detailed_cases = [
        {
            "test_case_id": f"DTC-{index:03d}",
            "title": f"Solution 1 detailed test for {item['coverage_label']}",
            "source_black_box_case_ids": item["source_test_case_ids"],
            "covered_coverage_items": [item["coverage_id"]],
            "preconditions": ["The application is running."],
            "steps": ["Submit the mapped password input."],
            "test_data": {"input": item["coverage_item"]},
            "expected_result": "The mapped expected result is observed.",
            "isolation_strategy": "Solution 1: one detailed test case is isolated for exactly one atomic coverage item.",
            "priority": "High",
        }
        for index, item in enumerate(remote_coverage_items, start=1)
    ]
    monkeypatch.setattr(
        "workspace_api.generate_black_box_tests_from_requirements_with_claude",
        lambda **kwargs: {"black_box_test_cases": remote_black_box_cases, "provider": {"mode": "remote-claude"}},
    )
    monkeypatch.setattr(
        "workspace_api.identify_coverage_items_with_claude",
        lambda **kwargs: {
            "coverage_items": remote_coverage_items,
            "coverage_mappings": remote_mappings,
            "black_box_test_cases": remote_black_box_cases,
            "provider": {"mode": "remote-claude"},
        },
    )
    monkeypatch.setattr(
        "workspace_api.generate_detailed_test_cases_with_claude",
        lambda **kwargs: {"detailed_test_cases": remote_detailed_cases, "provider": {"mode": "remote-claude"}},
    )
    monkeypatch.setattr(
        "workspace_api.analyze_coverage_with_claude",
        lambda **kwargs: {
            "coverage_summary": {
                "total_coverage_items": 3,
                "covered_coverage_items": 3,
                "uncovered_coverage_items": 0,
                "coverage_rate": 100.0,
                "black_box_test_cases": 3,
                "detailed_test_cases": 3,
            },
            "technique_summary": [],
            "coverage_gaps": [],
            "mapping_matrix": remote_mappings,
            "traceability_rows": [],
            "result_summary": "3/3 coverage items are covered.",
        },
    )
    client = app.test_client()
    structured_requirements = [
        {
            "requirement_id": "FR-01",
            "requirement": "Password length must be between 8 and 64 characters.",
            "input_fields": "password",
            "data_ranges": "8 | 64",
            "conditions": "password is submitted",
            "expected_action": "reject invalid password",
        }
    ]
    risk_analysis = [
        {
            "requirement": "FR-01",
            "risk_id": "R-001",
            "score": 20,
            "priority": "High",
        }
    ]

    black_box_response = client.post(
        "/api/black-box/generate",
        json={"structured_requirements": structured_requirements, "risk_analysis": risk_analysis},
    )
    assert black_box_response.status_code == 200
    black_box_cases = black_box_response.get_json()["black_box_test_cases"]
    assert {row["technique"] for row in black_box_cases} == {
        "Equivalence Partitioning",
        "Boundary Value Analysis",
        "Decision Table Testing",
    }
    assert all(
        not any(field in row for field in ("coverage", "coverage_item_id", "coverage_item_ids"))
        for row in black_box_cases
    )

    coverage_response = client.post(
        "/api/coverage/identify",
        json={
            "black_box_test_cases": black_box_cases,
            "structured_requirements": structured_requirements,
            "risk_analysis": risk_analysis,
        },
    )
    assert coverage_response.status_code == 200
    coverage_payload = coverage_response.get_json()
    assert {row["coverage_label"].split("-")[0] for row in coverage_payload["coverage_items"]} == {"EP", "BV", "DT"}

    detailed_response = client.post(
        "/api/detailed-tests/generate",
        json={
            "black_box_test_cases": coverage_payload["black_box_test_cases"],
            "coverage_items": coverage_payload["coverage_items"],
        },
    )
    assert detailed_response.status_code == 200
    detailed_cases = detailed_response.get_json()["detailed_test_cases"]
    assert len(detailed_cases) == len(coverage_payload["coverage_items"])
    assert "all_solutions" not in detailed_response.get_json()

    multi_solution_response = client.post(
        "/api/detailed-tests/generate",
        json={
            "black_box_test_cases": coverage_payload["black_box_test_cases"],
            "coverage_items": coverage_payload["coverage_items"],
            "coverage_mappings": coverage_payload["coverage_mappings"],
            "mode": "solution4",
            "include_all_solutions": True,
        },
    )
    assert multi_solution_response.status_code == 200
    multi_solution_payload = multi_solution_response.get_json()
    assert multi_solution_payload["selected_solution"] == "solution4"
    assert multi_solution_payload["detailed_test_cases"] == multi_solution_payload["all_solutions"]["solution4"]["test_cases"]
    assert {row["mode"] for row in multi_solution_payload["solution_summary"]} == {"solution1", "solution2", "solution3", "solution4"}

    result_response = client.post(
        "/api/result/analyze",
        json={
            "coverage_items": coverage_payload["coverage_items"],
            "coverage_mappings": coverage_payload["coverage_mappings"],
            "black_box_test_cases": coverage_payload["black_box_test_cases"],
            "detailed_test_cases": detailed_cases,
        },
    )
    assert result_response.status_code == 200
    assert result_response.get_json()["coverage_summary"]["coverage_rate"] == 100.0


def test_result_analysis_is_local_and_does_not_require_remote(monkeypatch):
    def _fail_remote():
        raise AssertionError("traceability matrix analysis must not inspect remote configuration")

    monkeypatch.setattr("workspace_api.current_remote_claude_config", _fail_remote)
    client = app.test_client()

    response = client.post(
        "/api/result/analyze",
        json={
            "coverage_items": [
                {
                    "coverage_id": "CI-001",
                    "coverage_label": "BV-001",
                    "coverage_item": "Title length minimum boundary",
                    "method": "Boundary Value Analysis",
                    "requirement": "QA-FR-01",
                }
            ],
            "coverage_mappings": [
                {
                    "coverage_id": "CI-001",
                    "coverage_label": "BV-001",
                    "test_case_ids": ["TC-BB-001"],
                    "technique": "Boundary Value Analysis",
                }
            ],
            "black_box_test_cases": [{"case_id": "TC-BB-001"}],
            "detailed_test_cases": [
                {
                    "test_case_id": "DTC-001",
                    "covered_coverage_items": ["CI-001"],
                }
            ],
        },
    )

    payload = response.get_json()
    assert response.status_code == 200
    assert payload["coverage_summary"]["coverage_rate"] == 100.0
    assert payload["traceability_rows"][0]["coverage_item_id"] == "CI-001"


def test_oracle_endpoint_accepts_requirement_direct_input_without_coverage(monkeypatch):
    monkeypatch.setattr("workspace_api.current_remote_claude_config", lambda: _ConfiguredRemote())

    def _generate_oracle(**kwargs):
        assert kwargs["coverage_items"] == []
        assert kwargs["black_box_test_cases"][0]["requirement_id"] == "QA-FR-01"
        return {
            "test_oracles": [
                {
                    "id": "ORACLE-DIRECT-001",
                    "test_case_id": "ORACLE-DIRECT-001",
                    "requirement_id": "QA-FR-01",
                    "coverage_item_id": "",
                    "test_data": ["session: missing"],
                    "expected_result": "The request is redirected to login.",
                    "oracle_basis": "Source code authentication guard supports QA-FR-01.",
                    "confidence": "High",
                    "review_required": False,
                }
            ]
        }

    monkeypatch.setattr("workspace_api.generate_test_oracles_with_claude", _generate_oracle)
    client = app.test_client()

    response = client.post(
        "/api/oracle/generate",
        json={
            "structured_requirements": [
                {
                    "id": "QA-FR-01",
                    "requirement_description": "Only authenticated users may access protected Q&A pages.",
                }
            ],
            "black_box_test_cases": [
                {
                    "id": "ORACLE-DIRECT-001",
                    "requirement_id": "QA-FR-01",
                    "test_data": ["session: missing"],
                }
            ],
        },
    )

    payload = response.get_json()
    assert response.status_code == 200
    assert payload["test_oracles"][0]["requirement_id"] == "QA-FR-01"
    assert payload["test_oracles"][0]["coverage_item_id"] == ""


def test_improvement_table_is_local_and_does_not_require_remote(monkeypatch):
    def _fail_remote():
        raise AssertionError("improvement table display must not inspect remote configuration")

    monkeypatch.setattr("workspace_api.current_remote_claude_config", _fail_remote)
    client = app.test_client()

    response = client.post(
        "/api/improvement/suggest",
        json={
            "coverage_gaps": [
                {
                    "coverage_id": "CI-002",
                    "coverage_label": "DT-002",
                    "coverage_item": "Missing invalid vote decision-table rule",
                    "method": "Decision Table Testing",
                    "coverage_status": "Uncovered",
                }
            ],
            "traceability_rows": [],
        },
    )

    payload = response.get_json()
    assert response.status_code == 200
    assert payload["improvements"][0]["coverage_item_id"] == "CI-002"
    assert payload["improvements"][0]["status"] == "Uncovered"
    assert "suggested_action" in payload["improvements"][0]


def test_ieee829_document_endpoints_require_remote_when_static_is_off(monkeypatch):
    monkeypatch.setattr("workspace_api.current_remote_claude_config", lambda: _UnconfiguredRemote())
    client = app.test_client()
    structured_requirements = [
        {
            "requirement_id": "QA-FR-01",
            "requirement": "Only authenticated users may access Q&A pages.",
            "input_fields": "session",
            "conditions": "authenticated | anonymous",
            "expected_action": "allow or reject access",
        }
    ]
    risk_analysis = [
        {
            "risk_id": "QA-R-001",
            "requirement": "QA-FR-01",
            "area": "Authentication",
            "risk_statement": "Anonymous users may access protected Q&A pages.",
            "likelihood": 3,
            "impact": 5,
            "score": 15,
            "priority": "High",
            "design_response": "Use authentication checks.",
        }
    ]

    plan_response = client.post(
        "/api/test-plan/generate",
        json={"structured_requirements": structured_requirements, "risk_analysis": risk_analysis},
    )
    design_response = client.post(
        "/api/test-design/generate",
        json={"structured_requirements": structured_requirements, "risk_analysis": risk_analysis},
    )
    document_response = client.post(
        "/api/document/ieee829/generate",
        json={
            "structured_requirements": structured_requirements,
            "risk_analysis": risk_analysis,
        },
    )

    assert plan_response.status_code == 400
    assert design_response.status_code == 400
    assert document_response.status_code == 400
    assert plan_response.get_json()["provider"]["required"] is True
    assert "Claude Code remote generation is required" in plan_response.get_json()["error"]


def test_test_plan_endpoint_accepts_structured_requirements_and_risk(monkeypatch):
    monkeypatch.setattr("workspace_api.current_remote_claude_config", lambda: _ConfiguredRemote())
    monkeypatch.setattr(
        "workspace_api.generate_test_plan_with_claude",
        lambda **kwargs: {
            "test_plan": {
                "document_type": "Test Plan",
                "language": kwargs["language"],
                "title": "Test Plan",
                "introduction": "Remote generated plan.",
            },
            "provider": {"mode": "remote-claude"},
        },
    )
    client = app.test_client()

    response = client.post(
        "/api/test-plan/generate",
        json={
            "target_module": "Protected Content",
            "structured_requirements": [
                {
                    "requirement_id": "FR-01",
                    "requirement": "Only authenticated users can access protected content.",
                    "input_fields": "session",
                    "conditions": "authenticated | anonymous",
                    "expected_action": "allow or reject access",
                }
            ],
            "risk_analysis": [
                {
                    "risk_id": "R-001",
                    "requirement": "FR-01",
                    "priority": "High",
                    "score": 15,
                }
            ],
        },
    )

    assert response.status_code == 200
    payload = response.get_json()
    assert payload["test_plan"]["language"] == "en-US"
    assert "Test Plan" in payload["test_plan"]["title"]
    assert not any("\u4e00" <= char <= "\u9fff" for char in str(payload["test_plan"]))


def test_test_plan_endpoint_requires_structured_requirements_and_risk(monkeypatch):
    monkeypatch.setattr("workspace_api.current_remote_claude_config", lambda: _ConfiguredRemote())
    client = app.test_client()

    missing_requirements = client.post(
        "/api/test-plan/generate",
        json={
            "target_module": "Protected Content",
            "risk_analysis": [{"risk_id": "R-001", "requirement": "FR-01", "priority": "High"}],
        },
    )
    missing_risk = client.post(
        "/api/test-plan/generate",
        json={
            "target_module": "Protected Content",
            "structured_requirements": [{"requirement_id": "FR-01", "requirement": "Protected access."}],
        },
    )

    assert missing_requirements.status_code == 400
    assert "structured requirements" in missing_requirements.get_json()["error"]
    assert missing_risk.status_code == 400
    assert "risk analysis" in missing_risk.get_json()["error"]


def test_overview_design_endpoint_accepts_requirements_and_risk_without_downstream_artifacts(monkeypatch):
    monkeypatch.setattr("workspace_api.current_remote_claude_config", lambda: _ConfiguredRemote())
    monkeypatch.setattr(
        "workspace_api.generate_test_design_specification_with_claude",
        lambda **kwargs: {
            "test_design_specification": {
                "document_type": "Overview Design",
                "language": kwargs["language"],
                "title": "Overview Design",
                "design_context": {
                    "workflow_rule": "Requirements -> Risk Analysis -> Test Plan -> Overview Design -> Coverage / Black-box / Detailed Test Cases -> Traceability Matrix -> Export"
                },
                "design_inputs": {
                    "coverage_item_count": len(kwargs["coverage_items"]),
                    "detailed_test_case_count": len(kwargs["detailed_test_cases"]),
                },
            },
            "provider": {"mode": "remote-claude"},
        },
    )
    client = app.test_client()
    structured_requirements = [
        {
            "requirement_id": "QA-FR-01",
            "requirement": "Only authenticated users may access Q&A pages.",
            "input_fields": "session",
            "conditions": "authenticated | anonymous",
            "expected_action": "allow or reject access",
        }
    ]
    risk_analysis = [
        {
            "risk_id": "QA-R-001",
            "requirement": "QA-FR-01",
            "area": "Authentication",
            "risk_statement": "Anonymous users may access protected Q&A pages.",
            "likelihood": 3,
            "impact": 5,
            "score": 15,
            "priority": "High",
            "design_response": "Use authentication checks.",
        }
    ]

    response = client.post(
        "/api/test-design/generate",
        json={"structured_requirements": structured_requirements, "risk_analysis": risk_analysis},
    )

    assert response.status_code == 200
    payload = response.get_json()
    assert payload["test_design_specification"]["title"] == "Overview Design"
    assert payload["test_design_specification"]["design_inputs"]["coverage_item_count"] == 0
    assert "Overview Design" in payload["test_design_specification"]["design_context"]["workflow_rule"]


def test_ieee829_document_endpoint_uses_local_traceability_analysis(monkeypatch):
    monkeypatch.setattr("workspace_api.current_remote_claude_config", lambda: _ConfiguredRemote())

    def _fail_remote_coverage(**kwargs):
        raise AssertionError("integrated document assembly must not call remote coverage analysis")

    def _assemble_document(**kwargs):
        assert kwargs["result_analysis"]["coverage_summary"]["coverage_rate"] == 100.0
        assert kwargs["result_analysis"]["traceability_rows"][0]["coverage_item_id"] == "CI-001"
        return {
            "integrated_ieee829_document": {
                "title": "Integrated Document",
                "format": "Markdown",
                "language": kwargs["language"],
                "markdown": "## Traceability Matrix\nLocal traceability was used.",
                "sections": ["Traceability Matrix"],
            }
        }

    monkeypatch.setattr("workspace_api.analyze_coverage_with_claude", _fail_remote_coverage)
    monkeypatch.setattr(
        "workspace_api.generate_test_plan_with_claude",
        lambda **kwargs: {"test_plan": {"document_type": "Test Plan", "language": kwargs["language"]}},
    )
    monkeypatch.setattr(
        "workspace_api.generate_test_design_specification_with_claude",
        lambda **kwargs: {"test_design_specification": {"document_type": "Overview Design", "language": kwargs["language"]}},
    )
    monkeypatch.setattr("workspace_api.assemble_ieee829_document_with_claude", _assemble_document)

    response = app.test_client().post(
        "/api/document/ieee829/generate",
        json={
            "structured_requirements": [{"requirement_id": "QA-FR-01", "requirement": "Q&A access is protected."}],
            "risk_analysis": [{"risk_id": "QA-R-001", "requirement": "QA-FR-01", "priority": "High"}],
            "black_box_test_cases": [{"case_id": "TC-BB-001"}],
            "coverage_items": [{"coverage_id": "CI-001", "coverage_label": "EP-001", "method": "Equivalence Partitioning"}],
            "coverage_mappings": [{"coverage_id": "CI-001", "coverage_label": "EP-001", "test_case_ids": ["TC-BB-001"]}],
            "detailed_test_cases": [{"test_case_id": "DTC-001", "covered_coverage_items": ["CI-001"]}],
        },
    )

    assert response.status_code == 200
    assert "Local traceability" in response.get_json()["integrated_ieee829_document"]["markdown"]


def test_overview_design_endpoint_requires_risk_analysis(monkeypatch):
    monkeypatch.setattr("workspace_api.current_remote_claude_config", lambda: _ConfiguredRemote())
    response = app.test_client().post(
        "/api/test-design/generate",
        json={
            "structured_requirements": [
                {
                    "requirement_id": "QA-FR-01",
                    "requirement": "Only authenticated users may access Q&A pages.",
                }
            ]
        },
    )

    assert response.status_code == 400
    assert "risk analysis" in response.get_json()["error"]
