from autotestdesign.state_model_generation import (
    _build_state_model_prompt,
    _normalize_coverage_criterion,
    _normalize_state_test_model,
    _sort_key_for_state_model,
)


def test_normalize_state_test_model_keeps_expected_shape():
    row = _normalize_state_test_model(
        {
            "id": "SM-FR-01-001",
            "requirement_id": "FR-01",
            "coverage_targets": "STATE-未登录 | STATE-已登录 | TR-FR-01-001",
            "model_scope": "登录会话生命周期",
            "modeling_layer": "Session Lifecycle",
            "model_boundary": "从提交登录到会话建立或拒绝",
            "states": ["未登录", "已登录", "账户锁定"],
            "state_definitions": [
                {
                    "id": "S0",
                    "name": "未登录",
                    "description": "没有有效会话",
                    "state_type": "initial",
                    "invariant": "session principal is absent",
                    "evidence": "Shiro subject is unauthenticated",
                }
            ],
            "initial_state": "未登录",
            "transitions": [
                {
                    "id": "TR-FR-01-001",
                    "from_state": "未登录",
                    "event": "提交正确账号密码",
                    "condition": "账户正常",
                    "guard_expression": "user.status == ACTIVE",
                    "to_state": "已登录",
                    "outcome": "session_created",
                    "expected_action": "允许登录并签发 Token",
                }
            ],
            "coverage_criterion": "全转换覆盖",
            "generated_sequences": [
                {
                    "id": "SEQ-FR-01-001",
                    "covered_states": "未登录 | 已登录",
                    "covered_transitions": ["TR-FR-01-001"],
                    "sequence_steps": "输入正确用户名密码 | 点击登录",
                    "expected_result": "进入已登录状态",
                    "test_priority": "高",
                    "optimization_rationale": "覆盖登录成功的最短状态路径",
                }
            ],
            "coverage_report": {
                "state_coverage": "66.7%",
                "transition_coverage": "100%",
                "covered_states": ["未登录", "已登录"],
                "covered_transitions": ["TR-FR-01-001"],
                "uncovered_states": ["账户锁定"],
                "uncovered_transitions": [],
                "uncovered_reasons": ["缺少锁定路径"],
            },
        },
        1,
        "All-State Coverage",
    )

    assert row["coverage_criterion"] == "All-Transition Coverage"
    assert row["model_scope"] == "登录会话生命周期"
    assert row["modeling_layer"] == "Session Lifecycle"
    assert row["state_definitions"][0]["invariant"] == "session principal is absent"
    assert row["coverage_targets"] == ["STATE-未登录", "STATE-已登录", "TR-FR-01-001"]
    assert row["states"] == ["未登录", "已登录", "账户锁定"]
    assert row["transitions"][0]["to_state"] == "已登录"
    assert row["transitions"][0]["guard_expression"] == "user.status == ACTIVE"
    assert row["transitions"][0]["outcome"] == "session_created"
    assert row["generated_sequences"][0]["covered_states"] == ["未登录", "已登录"]
    assert row["generated_sequences"][0]["test_priority"] == "High"
    assert row["generated_sequences"][0]["optimization_rationale"] == "覆盖登录成功的最短状态路径"
    assert row["generated_test_cases"][0]["source_sequence_id"] == "SEQ-FR-01-001"
    assert row["coverage_report"]["uncovered_states"] == ["账户锁定"]
    assert row["traceability"][0]["test_case_id"] == row["generated_test_cases"][0]["id"]


def test_normalize_coverage_criterion_supports_expected_values():
    assert _normalize_coverage_criterion("All-State Coverage") == "All-State Coverage"
    assert _normalize_coverage_criterion("All-Transition Coverage") == "All-Transition Coverage"
    assert _normalize_coverage_criterion("All-Path Coverage") == "All-Path Coverage"
    assert _normalize_coverage_criterion("Main-Path Coverage") == "Main-Path Coverage"
    assert _normalize_coverage_criterion("风险路径覆盖") == "Risk-Path Coverage"
    assert _normalize_coverage_criterion("最短测试序列覆盖") == "Shortest-Sequence Coverage"
    assert _normalize_coverage_criterion("状态覆盖") == "All-State Coverage"


def test_state_model_prompt_uses_requirements_code_and_criterion():
    prompt = _build_state_model_prompt(
        structured_requirements=[{"id": "FR-01", "requirement_description": "User can log in"}],
        coverage_criterion="All-State Coverage",
        remote_workdir="/tmp/app",
    )

    assert "white-box-state-modeling" in prompt
    assert "structured_requirements" in prompt
    assert "implementation code" in prompt
    assert "state_table" in prompt
    assert "state_transition_table" in prompt
    assert "all_state_optimal_sequence_table" in prompt
    assert "white_box_test_case_table" in prompt
    assert "coverage_criterion" in prompt
    assert "expected_state_assertion" in prompt


def test_sort_state_models_by_requirement_then_id():
    rows = [
        {"id": "SM-02", "requirement_id": "FR-02"},
        {"id": "SM-01", "requirement_id": "FR-01"},
        {"id": "SM-03", "requirement_id": "FR-01"},
    ]

    sorted_rows = sorted(rows, key=_sort_key_for_state_model)

    assert [row["id"] for row in sorted_rows] == ["SM-01", "SM-03", "SM-02"]
