from __future__ import annotations

from .models import TestCase


PRIORITY_ORDER = {"High": 0, "Medium": 1, "Low": 2}


def optimize_suite(test_cases: list[TestCase], max_cases: int | None = None) -> list[TestCase]:
    """Greedy risk-and-coverage optimization for a generated suite."""
    sorted_cases = sorted(
        test_cases,
        key=lambda case: (
            PRIORITY_ORDER.get(case.priority, 9),
            -len(set(case.coverage_item_ids)),
            case.technique,
            case.test_id,
        ),
    )
    selected: list[TestCase] = []
    covered: set[str] = set()
    signatures: set[tuple[str, str, tuple[str, ...]]] = set()

    for case in sorted_cases:
        coverage = set(case.coverage_item_ids)
        signature = (case.requirement_id, case.expected_result, tuple(sorted(coverage)))
        adds_coverage = bool(coverage - covered)
        is_high_risk = case.priority == "High"
        if signature in signatures:
            continue
        if adds_coverage or is_high_risk:
            selected.append(case)
            covered.update(coverage)
            signatures.add(signature)
        if max_cases is not None and len(selected) >= max_cases:
            break

    return sorted(selected, key=lambda case: case.test_id)

