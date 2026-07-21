from __future__ import annotations

from itertools import count
from typing import Callable, Iterable

from .models import CoverageItem, RiskScore, Strategy, StructuredRequirement, TestCase
from .oracle import synthesize_expected_result
from .skill_registry import skill_ids_for_test_case


def select_strategies(structured_requirements: list[StructuredRequirement]) -> list[Strategy]:
    strategies = []
    for requirement in structured_requirements:
        item_types = {item.item_type for item in requirement.coverage_items}
        techniques = ["Equivalence Partitioning", "Decision Table Testing"]
        if "Boundary" in item_types:
            techniques.append("Boundary Value Analysis")

        entry_criteria = ["Requirements are structured and reviewed",
                          "Test data profiles are prepared",
                          "Target application is deployed and accessible"]
        exit_criteria = _derive_exit_criteria(techniques)
        test_environment_needs = _derive_environment_needs(techniques)

        strategies.append(
            Strategy(
                requirement_id=requirement.requirement.requirement_id,
                techniques=techniques,
                rationale="Technique selection is based on extracted inputs, ranges, and conditions from the requirement.",
                entry_criteria=entry_criteria,
                exit_criteria=exit_criteria,
                test_environment_needs=test_environment_needs,
            )
        )
    return strategies


def _detect_fields_from_coverage(coverage_items: list[CoverageItem]) -> set[str]:
    """Detect input field names from coverage items."""
    fields: set[str] = set()
    for item in coverage_items:
        if item.item_type == "Input Field" and item.name:
            fields.add(item.name.lower())
    return fields


def generate_all_tests(
    structured_requirements: list[StructuredRequirement],
    risk_scores: list[RiskScore],
    strategies: list[Strategy] | None = None,
    oracle_callback: Callable[[StructuredRequirement, dict[str, object], str], str] | None = None,
) -> list[TestCase]:
    risk_by_id = {risk.requirement_id: risk for risk in risk_scores}
    strategy_by_id = {strategy.requirement_id: strategy for strategy in (strategies or [])}
    id_counter = count(1)
    tests: list[TestCase] = []
    for requirement in structured_requirements:
        risk = risk_by_id[requirement.requirement.requirement_id]
        selected = set(strategy_by_id.get(requirement.requirement.requirement_id, Strategy("", [], "")).techniques)
        if not selected or "Equivalence Partitioning" in selected:
            tests.extend(_generate_equivalence_cases(requirement, risk, id_counter, oracle_callback))
        if not selected or "Boundary Value Analysis" in selected:
            tests.extend(_generate_boundary_cases(requirement, risk, id_counter, oracle_callback))
        if not selected or "Decision Table Testing" in selected:
            tests.extend(_generate_decision_table_cases(requirement, risk, id_counter, oracle_callback))
    return tests


def _generate_equivalence_cases(
    requirement: StructuredRequirement,
    risk: RiskScore,
    id_counter: Iterable[int],
    oracle_callback: Callable[[StructuredRequirement, dict[str, object], str], str] | None,
) -> list[TestCase]:
    tests: list[TestCase] = []
    fields = _detect_fields_from_coverage(requirement.coverage_items)
    if "username" in fields:
        tests.append(
            _case(
                next(id_counter),
                requirement,
                risk,
                "Equivalence Partitioning",
                "Valid username and password are accepted",
                _coverage(requirement, ["Equivalence Partition", "Expected Action"]),
                {"username_class": "valid", "password_class": "valid", "valid_credentials": True},
                [
                    "Open the target authentication page or prepare an authenticated request.",
                    "Enter a valid username and valid password.",
                    "Submit the authentication or protected-resource request.",
                ],
                oracle_callback,
            )
        )
        tests.append(
            _case(
                next(id_counter),
                requirement,
                risk,
                "Equivalence Partitioning",
                "Malformed username is rejected",
                _coverage(requirement, ["Equivalence Partition", "Condition"]),
                {"username_class": "malformed", "password_class": "valid", "valid_credentials": False},
                [
                    "Open the target authentication page or prepare an authenticated request.",
                    "Enter a username containing an unsupported character.",
                    "Enter a syntactically valid password.",
                    "Submit the authentication or protected-resource request.",
                ],
                oracle_callback,
            )
        )
    if "password" in fields:
        tests.append(
            _case(
                next(id_counter),
                requirement,
                risk,
                "Equivalence Partitioning",
                "Invalid password is rejected",
                _coverage(requirement, ["Equivalence Partition", "Condition"]),
                {"username_class": "valid", "password_class": "valid_format_wrong_secret", "valid_credentials": False},
                [
                    "Open the target authentication page or prepare an authenticated request.",
                    "Enter an existing username.",
                    "Enter an incorrect password that still satisfies format rules.",
                    "Submit the authentication or protected-resource request.",
                ],
                oracle_callback,
            )
        )
    if "account_status" in fields:
        tests.append(
            _case(
                next(id_counter),
                requirement,
                risk,
                "Equivalence Partitioning",
                "Locked account class is rejected",
                _coverage(requirement, ["Equivalence Partition", "State"]),
                {"account_status": "locked", "username_class": "valid", "password_class": "valid"},
                [
                    "Set account status to locked.",
                    "Open the target authentication page or prepare an authenticated request.",
                    "Submit otherwise valid credentials.",
                ],
                oracle_callback,
            )
        )
    if not tests:
        representative_items = [
            item
            for item in requirement.coverage_items
            if item.item_type in {"Input Field", "Equivalence Partition", "Condition", "Expected Action"}
        ] or requirement.coverage_items[:1]
        for item in representative_items[:2]:
            tests.append(
                _case(
                    next(id_counter),
                    requirement,
                    risk,
                    "Equivalence Partitioning",
                    f"Valid class for {item.name or item.item_type}",
                    _coverage(requirement, ["Equivalence Partition", "Input Field", "Expected Action"]),
                    {
                        "partition_class": "valid",
                        "coverage_item": item.item_id,
                        "input_condition": item.description or item.name,
                    },
                    [
                        "Prepare a valid data and user-state combination for the coverage item.",
                        "Execute the target feature action represented by the coverage item.",
                        "Observe the response and persisted application state.",
                    ],
                    oracle_callback,
                )
            )
            tests.append(
                _case(
                    next(id_counter),
                    requirement,
                    risk,
                    "Equivalence Partitioning",
                    f"Invalid class for {item.name or item.item_type}",
                    _coverage(requirement, ["Equivalence Partition", "Input Field", "Condition"]),
                    {
                        "partition_class": "invalid",
                        "coverage_item": item.item_id,
                        "input_condition": item.description or item.name,
                    },
                    [
                        "Prepare an invalid or unauthorized data and user-state combination for the coverage item.",
                        "Execute the target feature action represented by the coverage item.",
                        "Verify that the application rejects the action and does not create an inconsistent state.",
                    ],
                    oracle_callback,
                )
            )
    return tests


def _generate_boundary_cases(
    requirement: StructuredRequirement,
    risk: RiskScore,
    id_counter: Iterable[int],
    oracle_callback: Callable[[StructuredRequirement, dict[str, object], str], str] | None,
) -> list[TestCase]:
    tests: list[TestCase] = []
    fields = _detect_fields_from_coverage(requirement.coverage_items)
    if "username" in fields:
        for label, length, valid in [
            ("username below minimum length", 2, False),
            ("username at minimum length", 3, True),
            ("username at maximum length", 20, True),
            ("username above maximum length", 21, False),
        ]:
            tests.append(
                _case(
                    next(id_counter),
                    requirement,
                    risk,
                    "Boundary Value Analysis",
                    label.title(),
                    _coverage(requirement, ["Boundary"]),
                    {"username_length": length, "username_class": "valid" if valid else "too_short" if length < 3 else "too_long"},
                    ["Open the target authentication page or prepare an authenticated request.", f"Enter a username with {length} characters.", "Submit the authentication or protected-resource request."],
                    oracle_callback,
                )
            )
    if "password" in fields:
        for label, length, valid in [
            ("password below minimum length", 7, False),
            ("password at minimum length", 8, True),
            ("password at maximum length", 64, True),
            ("password above maximum length", 65, False),
        ]:
            tests.append(
                _case(
                    next(id_counter),
                    requirement,
                    risk,
                    "Boundary Value Analysis",
                    label.title(),
                    _coverage(requirement, ["Boundary"]),
                    {"password_length": length, "password_class": "valid" if valid else "too_short" if length < 8 else "too_long"},
                    ["Open the target authentication page or prepare an authenticated request.", f"Enter a password with {length} characters.", "Submit the authentication or protected-resource request."],
                    oracle_callback,
                )
            )
    if "failed_attempt_count" in fields:
        for count_value in [2, 3, 4]:
            tests.append(
                _case(
                    next(id_counter),
                    requirement,
                    risk,
                    "Boundary Value Analysis",
                    f"Failed attempt boundary {count_value}",
                    _coverage(requirement, ["Boundary", "Transition"]),
                    {"failed_attempt_count": count_value, "valid_credentials": False},
                    [
                        f"Prepare an account with {count_value - 1} prior failed attempts.",
                        "Submit one additional invalid login attempt.",
                        "Observe account status and message.",
                    ],
                    oracle_callback,
                )
            )
    if not tests:
        boundary_items = [item for item in requirement.coverage_items if item.item_type == "Boundary"]
        for item in boundary_items[:2]:
            for label, offset in [("below minimum", -1), ("at boundary", 0), ("above maximum", 1)]:
                tests.append(
                    _case(
                        next(id_counter),
                        requirement,
                        risk,
                        "Boundary Value Analysis",
                        f"{item.name or 'Detected range'} {label}".title(),
                        [item.item_id],
                        {
                            "boundary_relation": label,
                            "boundary_offset": offset,
                            "data_range": item.data_range,
                            "coverage_item": item.item_id,
                        },
                        [
                            f"Prepare test data at the {label} point for {item.data_range or item.name}.",
                            "Execute the target feature action with the prepared boundary data.",
                            "Verify response validation and persisted state.",
                        ],
                        oracle_callback,
                    )
                )
    return tests


def _generate_decision_table_cases(
    requirement: StructuredRequirement,
    risk: RiskScore,
    id_counter: Iterable[int],
    oracle_callback: Callable[[StructuredRequirement, dict[str, object], str], str] | None,
) -> list[TestCase]:
    text = requirement.requirement.raw_text.lower()
    if not any(keyword in text for keyword in ["credential", "password", "locked", "login", "session"]):
        if not any(item.item_type in {"Condition", "Expected Action"} for item in requirement.coverage_items):
            return []
        rows = [
            ("Primary condition is satisfied", True, "allowed"),
            ("Primary condition is not satisfied", False, "rejected"),
            ("Invalid action under otherwise valid state", True, "rejected"),
        ]
        tests = []
        for title, condition_state, outcome in rows:
            tests.append(
                _case(
                    next(id_counter),
                    requirement,
                    risk,
                    "Decision Table Testing",
                    title,
                    _coverage(requirement, ["Condition", "Expected Action"]),
                    {
                        "condition_state": condition_state,
                        "decision_table_outcome": outcome,
                        "requirement_text": requirement.requirement.raw_text[:120],
                    },
                    [
                        f"Set the requirement condition state to {condition_state}.",
                        "Execute the action described by the requirement.",
                        "Compare the observed outcome with the expected decision-table action.",
                    ],
                    oracle_callback,
                )
            )
        return tests

    rows = [
        ("Valid credentials and active account", True, "active", "active", "dashboard"),
        ("Invalid credentials and active account", False, "active", "active", "error"),
        ("Valid credentials but locked account", True, "locked", "active", "locked error"),
        ("Valid credentials with expired session access", True, "active", "expired", "login redirect"),
    ]
    tests = []
    for title, valid, account_status, session, outcome in rows:
        tests.append(
            _case(
                next(id_counter),
                requirement,
                risk,
                "Decision Table Testing",
                title,
                _coverage(requirement, ["Condition", "Expected Action", "State"]),
                {
                    "valid_credentials": valid,
                    "account_status": account_status,
                    "session": session,
                    "decision_table_outcome": outcome,
                },
                [
                    f"Set account status to {account_status}.",
                    f"Set session state to {session}.",
                    "Submit the credential or access request represented by the row.",
                    "Compare the actual result with the decision-table action.",
                ],
                oracle_callback,
            )
        )
    return tests


def _case(
    numeric_id: int,
    requirement: StructuredRequirement,
    risk: RiskScore,
    technique: str,
    title: str,
    coverage_item_ids: list[str],
    test_data: dict[str, object],
    steps: list[str],
    oracle_callback: Callable[[StructuredRequirement, dict[str, object], str], str] | None,
) -> TestCase:
    fallback_result = synthesize_expected_result(requirement, test_data)
    expected_result = oracle_callback(requirement, test_data, fallback_result) if oracle_callback else fallback_result
    risk_score = _derive_test_case_risk_score(requirement, risk, technique, coverage_item_ids)
    return TestCase(
        test_id=f"TC-{numeric_id:03d}",
        requirement_id=requirement.requirement.requirement_id,
        title=title,
        technique=technique,
        priority=risk.priority,
        risk_id=risk.risk_id,
        risk_score=risk_score,
        coverage_item_ids=coverage_item_ids,
        preconditions=["Target application is deployed and test data is reset to a known state."],
        steps=steps,
        test_data=test_data,
        expected_result=expected_result,
        traceability=f"{requirement.requirement.requirement_id} -> {technique} -> {', '.join(coverage_item_ids[:4])}",
        automated=technique in {"Equivalence Partitioning", "Boundary Value Analysis", "Decision Table Testing"},
        skill_ids=skill_ids_for_test_case(technique),
        post_conditions=_derive_post_conditions(technique, test_data),
        test_level=_derive_test_level(technique),
        test_type=_derive_test_type(technique),
        execution_status="Not Run",
    )


def _coverage(requirement: StructuredRequirement, item_types: list[str]) -> list[str]:
    wanted = set(item_types)
    ids = [item.item_id for item in requirement.coverage_items if item.item_type in wanted]
    if ids:
        return ids[:8]
    return [item.item_id for item in requirement.coverage_items[:4]]


def _derive_post_conditions(technique: str, test_data: dict[str, object]) -> list[str]:
    """Derive post-conditions from test technique and data for ISTQB compliance."""
    post_conditions: list[str] = []
    if test_data.get("valid_credentials") is True:
        post_conditions.append("User session is active and a valid token has been issued")
    if test_data.get("valid_credentials") is False:
        post_conditions.append("No session token has been issued; failed-attempt counter is incremented")
    if test_data.get("account_status") == "locked":
        post_conditions.append("Account remains in locked state; all login attempts are rejected")
    if technique == "Boundary Value Analysis":
        post_conditions.append("System state is consistent after boundary input processing")
    if technique == "Decision Table Testing":
        post_conditions.append("System state matches the expected decision-table outcome")
    if technique == "State Transition Testing":
        post_conditions.append("System is in the expected target state after transition")
    if not post_conditions:
        post_conditions.append("System state is consistent with the expected result")
    return post_conditions


def _derive_test_level(technique: str) -> str:
    """Map technique to ISTQB test level."""
    if technique in {"Equivalence Partitioning", "Boundary Value Analysis", "Decision Table Testing"}:
        return "System"
    if technique == "State Transition Testing":
        return "System"
    return "System"


def _derive_test_type(technique: str) -> str:
    """Map technique to ISTQB test type."""
    return "Functional"


def _derive_test_case_risk_score(
    requirement: StructuredRequirement,
    risk: RiskScore,
    technique: str,
    coverage_item_ids: list[str],
) -> int:
    coverage_lookup = {item.item_id: item for item in requirement.coverage_items}
    linked_scores = [coverage_lookup[item_id].risk_score for item_id in coverage_item_ids if item_id in coverage_lookup]
    base_score = max(linked_scores) if linked_scores else int(round(risk.total_score))
    adjustment = {
        "Decision Table Testing": 6,
        "Boundary Value Analysis": 4,
        "Equivalence Partitioning": 2,
    }.get(technique, 0)
    return max(0, min(100, int(round(base_score + adjustment))))


def _derive_exit_criteria(techniques: list[str]) -> list[str]:
    """Derive ISTQB-aligned exit criteria from selected techniques."""
    criteria: list[str] = []
    technique_set = set(techniques)
    if "Equivalence Partitioning" in technique_set:
        criteria.append("All identified equivalence partitions are covered by at least one test case")
    if "Boundary Value Analysis" in technique_set:
        criteria.append("All boundary values (min-1, min, max, max+1) are exercised")
    if "Decision Table Testing" in technique_set:
        criteria.append("All decision-table rule columns are covered")
    if not criteria:
        criteria.append("All identified coverage items are addressed by at least one test case")
    criteria.append("No critical or high-priority risk items remain untested")
    return criteria


def _derive_environment_needs(techniques: list[str]) -> list[str]:
    """Derive test environment needs from selected techniques."""
    needs = [
        "Django/Flask test client or equivalent web application harness",
        "Pre-configured test users, roles, and target application records",
        "Isolated test database or reset mechanism between test runs",
    ]
    return needs
