---
name: evidence-based-improvement
description: Propose concrete improvements from coverage gaps and traceability evidence. Use when AutoTestDesign must show the designer's interactive improvement loop with newly added valid coverage items, revised strategies, or added test cases.
---

# Evidence-Based Improvement

## Goal

Turn coverage analysis evidence into concrete next actions that the human designer can apply in AutoTestDesign.

This skill supports the assignment requirement:

```text
results analysis -> improvement with evidence -> newly added valid coverage items and test cases
```

## Inputs

Use:

- `coverage_gaps`
- `traceability_rows`
- coverage status
- missing or weak `test_case_ids`
- test methods
- requirement IDs and coverage item IDs

Every suggestion must be grounded in at least one input row.

## Improvement Types

Suggest one of these concrete actions when appropriate:

- add a missing test case for an `Uncovered` coverage item
- add a missing boundary value for a `Boundary Value Analysis` item
- add a missing condition combination for a `Decision Table Testing` item
- add a missing valid or invalid class for an `Equivalence Partitioning` item
- add a state transition sequence for a state-dependent item
- add or revise a state-model transition, sequence, or sequence-derived test case for a guard, branch, or exception path
- revise an expected result when the oracle is too vague
- split an oversized coverage item into smaller focused items

Do not give generic process advice.

## New Test Case Rules

When `new_test_case` is populated, include enough detail for designer review:

- test method
- requirement ID
- coverage item ID
- precondition or condition combination
- concrete test data when applicable
- expected observable result

Example:

```text
Add Decision Table test for CI-FR-03-04: condition user_status=locked and password=correct; expected result login rejected, no session created, lockout message shown.
```

## Output Contract

Return JSON only.

The root object must contain exactly:

- `improvements`

Each item in `improvements` must include:

- `evidence`
- `improvement_action`
- `new_test_case`

## Quality Gates

- `evidence` must mention the affected coverage item ID when available.
- `improvement_action` must be an action the designer can perform in the editable workflow.
- `new_test_case` must not invent behavior unsupported by the gap or traceability evidence.
- Keep wording concise and reviewable.
