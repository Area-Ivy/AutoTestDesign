---
name: suite-optimization
description: Prioritize and minimize generated suites using risk, coverage efficiency, duplicate reduction, and execution value. Use when AutoTestDesign needs FR 7.0 optimization, optimized execution order, or evidence that the final suite preserves important coverage.
---

# Suite Optimization

## Goal

Select a smaller or better-ordered suite that keeps high-value coverage and risk protection.

The optimized suite must be explainable to a human designer and traceable to:

- requirement IDs
- coverage item IDs
- test methods
- test priorities
- expected results

## Selection Rules

Use greedy risk-and-coverage reasoning:

1. Sort by `High`, then `Medium`, then `Low`.
2. Prefer tests that add coverage item IDs not yet selected.
3. Retain High-priority tests when they provide unique risk evidence, even if coverage overlaps.
4. Keep method diversity when it matters: do not remove all boundary tests, all decision-table tests, or all white-box path tests for a high-risk requirement.
5. Remove duplicate signatures with the same requirement, expected result, and coverage set.
6. Do not select IDs that are not present in the input suite.

## What Counts As Duplicate

Treat tests as duplicates when they have the same:

- requirement ID
- coverage item set
- expected result
- materially identical test data or path

Do not treat tests as duplicates when they cover:

- different boundary values
- different decision-table condition combinations
- different equivalence classes
- different states or transitions
- different code branches or exception paths

## Output Contract

Return JSON only.

The root object must contain:

- `selected_test_ids`
- `rationale`
- `review_suggestions`

`selected_test_ids` must be ordered by recommended execution priority.

`rationale` must briefly explain the risk and coverage tradeoff.

`review_suggestions` should identify any remaining human decisions, such as low-priority redundant tests that might still be useful for regression.

## Quality Gates

- Never output a selected ID that was not in the input.
- Preserve at least one test for every high-risk coverage area when possible.
- Prefer coverage preservation over making the suite artificially small.
- Explain any aggressive reduction in `rationale`.
