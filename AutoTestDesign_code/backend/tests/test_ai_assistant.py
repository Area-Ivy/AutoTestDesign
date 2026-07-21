from autotestdesign.ai_assistant import (
    merge_risk_scores_with_ai,
    merge_strategies_with_ai,
    merge_structured_with_ai,
)
from autotestdesign.models import CoverageItem, RequirementInput, RiskScore, Strategy, StructuredRequirement
from autotestdesign.remote_claude import JSON_OUTPUT_END, JSON_OUTPUT_START, extract_json_payload


def _sample_structured_requirement() -> StructuredRequirement:
    requirement = RequirementInput(
        requirement_id="LR-001",
        module="Authentication",
        title="Successful login",
        raw_text="When an active user submits a valid username and password, the system shall authenticate the user.",
        source="sample",
    )
    return StructuredRequirement(
        requirement=requirement,
        coverage_items=[
            CoverageItem(
                item_id="LR-001-CI-EP-USERNAME",
                requirement_id="LR-001",
                item_type="Equivalence Partition",
                name="username valid and invalid classes",
                description="Partition username into valid, invalid, empty, and malformed classes.",
            )
        ],
    )


def test_extract_json_payload_supports_fenced_json():
    payload = extract_json_payload(
        """Some intro
```json
{"status": "ok", "value": 3}
```
"""
    )
    assert payload["status"] == "ok"
    assert payload["value"] == 3


def test_extract_json_payload_prefers_autotestdesign_markers():
    payload = extract_json_payload(
        f"""Tool output and notes before final answer.
```json
{{"status": "wrong"}}
```
{JSON_OUTPUT_START}
{{"status": "ok", "items": [1, 2]}}
{JSON_OUTPUT_END}
Trailing shell output.
"""
    )

    assert payload == {"status": "ok", "items": [1, 2]}


def test_merge_structured_with_ai_adds_ai_coverage():
    structured = _sample_structured_requirement()
    payload = {
        "requirements": [
            {
                "requirement_id": "LR-001",
                "coverage_items": [
                    {
                        "item_type": "Condition",
                        "name": "logged_out_condition",
                        "description": "Logout condition should be covered.",
                        "rationale": "AI found an implementation-driven condition.",
                    }
                ],
            }
        ]
    }
    merged = merge_structured_with_ai([structured], payload)[0]

    assert any(item.source == "ai_remote_claude_code" for item in merged.coverage_items)


def test_merge_risk_scores_with_ai_overrides_scores_and_priority():
    base = [
        RiskScore(
            requirement_id="LR-001",
            likelihood=50,
            impact=60,
            security_impact=55,
            complexity=45,
            usage_frequency=65,
            total_score=55.0,
            priority="Medium",
            rationale="baseline",
        )
    ]
    merged = merge_risk_scores_with_ai(
        base,
        {
            "risk_scores": [
                {
                    "requirement_id": "LR-001",
                    "likelihood": 88,
                    "impact": 91,
                    "security_impact": 92,
                    "complexity": 70,
                    "usage_frequency": 85,
                    "total_score": 86.4,
                    "priority": "High",
                    "rationale": "AI found elevated authentication risk.",
                }
            ]
        },
    )

    assert merged[0].priority == "High"
    assert merged[0].likelihood == 88
    assert merged[0].rationale == "AI found elevated authentication risk."


def test_merge_strategies_with_ai_merges_techniques_and_rationale():
    base = [Strategy(requirement_id="LR-001", techniques=["Equivalence Partitioning"], rationale="baseline")]
    merged = merge_strategies_with_ai(
        base,
        {
            "strategies": [
                {
                    "requirement_id": "LR-001",
                    "techniques": ["Decision Table Testing", "State Transition Testing"],
                    "rationale": "AI found stateful and conditional behavior.",
                }
            ]
        },
    )

    assert "Equivalence Partitioning" in merged[0].techniques
    assert "Decision Table Testing" in merged[0].techniques
    assert merged[0].rationale == "AI found stateful and conditional behavior."
