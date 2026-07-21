---
name: oracle-generation
description: Synthesize expected results and oracle rationale from requirement intent, test data, state context, and implementation evidence. Use when AutoTestDesign needs FR 5.0 expected-result generation or assertion-ready oracle text.
---

# Oracle Generation

## Goal

Generate concrete, observable, and reviewable expected results for generated tests.

An oracle must answer:

```text
How can the tester know whether this test passed?
```

## Code Inspection Workflow

Before producing JSON, inspect the actual source code in the workspace:

1. Use bash tools to locate source files relevant to the requirement_id and test data.
2. Read the code logic in controllers, services, models, middleware, and validators.
3. Trace the code path the test data would trigger.
4. Identify exact return values, error messages, status codes, state changes, and side effects.

## Evidence Sources

Use evidence in this order:

1. actual implementation code in the workspace (highest weight)
2. explicit requirement expected actions
3. coverage item test point
4. concrete test data and preconditions
5. state-model transitions or final state
6. existing expected result in the reviewed test case

If evidence is incomplete or conflicting, mark the oracle for review instead of inventing certainty.

## Expected Result Rules

Expected results must be assertion-ready and may include:

- response status
- validation message
- redirect target
- created or absent session/token
- state transition
- database or in-memory state change
- access decision
- exported artifact
- error response body

Avoid vague phrases:

- works correctly
- behaves normally
- error occurs
- validation fails
- should be successful

Replace them with observable outcomes.

## Confidence Rules

Use:

- `High` when the expected behavior is explicitly stated or directly supported by inspected code
- `Medium` when behavior is strongly implied by conditions and expected actions
- `Low` when the requirement is incomplete, ambiguous, or conflicts with code evidence

Set `review_required` to `true` when confidence is `Low` or when evidence conflicts.

## Output Contract

Return JSON only.

Each oracle row must include:

- `id`
- `test_case_id`
- `requirement_id`
- `coverage_item_id`
- `test_data`
- `expected_result`
- `oracle_basis`
- `confidence`
- `review_required`

## Quality Gates

- Generate one oracle for every input test case.
- Preserve `test_case_id`, `requirement_id`, and `coverage_item_id`.
- `oracle_basis` must explain the evidence used.
- Do not contradict reviewed test data.
