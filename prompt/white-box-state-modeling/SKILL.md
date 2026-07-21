---
name: white-box-state-modeling
description: Generate four white-box state-modeling tables from structured requirements and implementation evidence, using the selected coverage criterion.
---

# White-Box State Modeling

## Goal

Generate the white-box part of the detailed design in one pass.

Output exactly four tables:

1. State Table
2. State Transition Table
3. Optimal Sequence Table
4. White-Box Test Case Table

## Inputs

Use:

- `structured_requirements`
- `coverage_criterion`
- implementation code in the current workspace when available

Default to `All-State Coverage` when no criterion is supplied.

Supported criteria:

- `All-State Coverage`
- `All-Transition Coverage`
- `All-Path Coverage`
- `Main-Path Coverage`
- `Risk-Path Coverage`
- `Shortest-Sequence Coverage`

## Dependency Contract

Required inputs:

- `structured_requirements`
- `coverage_criterion`

Required evidence:

- source code in the current workspace when available

Optional context:

- target module name
- designer intent

Do not use black-box coverage mappings, detailed cases, test oracle rows, execution logs, or defect results as required inputs for this stage.

If implementation code is not available or cannot be inspected, generate only requirement-supported state evidence and set observable evidence conservatively. Do not invent routes, functions, database fields, or hidden state.

## Source Inspection Rules

When code is available:

- inspect route handlers, controllers, views, services, middleware, validators, models, and configuration that match the requirement IDs or module scope
- identify persistent or observable states from actual guards, branches, validation paths, object lifecycle changes, session checks, and data mutations
- identify transitions from actual events, methods, requests, guards, and expected actions
- cite observable evidence in plain language, such as response status, redirect, model state, session state, or stored object mutation

## Modeling Rules

States must be persistent or observable system conditions, not one-time messages.

Transitions must have a source state, event or guard, target state, and expected action.

The optimal sequence table must reflect the selected `coverage_criterion`.

The test case table must translate the sequence into executable checks.

## Coverage Criterion Rules

- `All-State Coverage`: sequences must visit every modeled state at least once.
- `All-Transition Coverage`: sequences must exercise every modeled transition at least once.
- `All-Path Coverage`: sequences should cover material acyclic paths when the model is small enough; avoid path explosion.
- `Main-Path Coverage`: sequences should cover the normal user workflow and major success path.
- `Risk-Path Coverage`: sequences should prioritize high-risk rejected, security, authorization, validation, or state-integrity paths.
- `Shortest-Sequence Coverage`: sequences should minimize setup and repeated transitions while preserving criterion coverage.

## Table Construction Rules

State table:

- `state_id` must be stable, such as `S0`, `S1`, etc.
- `state_name` should be short and observable.
- `meaning` should explain the state in test-design language.
- `observable_evidence` should name how a tester or assertion can recognize the state.

Transition table:

- `transition_id` must be stable, such as `TR-01`.
- `event_guard` must describe the action and condition that trigger the transition.
- `expected_action` must be observable.

Optimal sequence table:

- `ordered_test_case_sequence` must use generated white-box test case IDs.
- `covered_states` must align with the selected criterion.
- `why_optimal` must explain why the sequence satisfies the criterion efficiently.

White-box test case table:

- `operation_input` must be executable or directly implementable.
- `expected_state_assertion` must connect the operation to a state or transition assertion.

## Output Contract

Return JSON only. The root object must contain only:

- `state_table`
- `state_transition_table`
- `all_state_optimal_sequence_table`
- `white_box_test_case_table`

### `state_table`

Each row must contain:

- `state_id`
- `state_name`
- `meaning`
- `observable_evidence`

### `state_transition_table`

Each row must contain:

- `transition_id`
- `from_state`
- `event_guard`
- `to_state`
- `expected_action`

### `all_state_optimal_sequence_table`

Each row must contain:

- `sequence_id`
- `coverage_criterion`
- `ordered_test_case_sequence`
- `corresponding_state_path`
- `covered_states`
- `why_optimal`

### `white_box_test_case_table`

Each row must contain:

- `test_case_id`
- `purpose`
- `precondition`
- `operation_input`
- `expected_state_assertion`

## Output JSON Shape

```json
{
  "state_table": [
    {
      "state_id": "S0",
      "state_name": "Anonymous",
      "meaning": "The user is not logged in and accesses protected Q&A functionality.",
      "observable_evidence": "Django client is not logged in."
    }
  ],
  "state_transition_table": [
    {
      "transition_id": "TR-01",
      "from_state": "S0 Anonymous",
      "event_guard": "Anonymous user accesses Q&A page",
      "to_state": "S8 Rejected",
      "expected_action": "Redirect to login; no Q&A data mutation"
    }
  ],
  "all_state_optimal_sequence_table": [
    {
      "sequence_id": "WB-SEQ-AS-01",
      "coverage_criterion": "All-State Coverage",
      "ordered_test_case_sequence": "TC-QA-001 -> TC-QA-003",
      "corresponding_state_path": "S0 -> S8 -> S1",
      "covered_states": "S0, S1, S8",
      "why_optimal": "Visits each modeled state at least once with minimal repeated setup."
    }
  ],
  "white_box_test_case_table": [
    {
      "test_case_id": "TC-QA-001",
      "purpose": "Verify anonymous Q&A access is rejected",
      "precondition": "User is not logged in",
      "operation_input": "GET Q&A list page",
      "expected_state_assertion": "S0 -> S8; response redirects to login; no Q&A data mutation"
    }
  ]
}
```

## Quality Rules

- Keep all four tables present even if one has few rows.
- Use the selected coverage criterion in every sequence row.
- Do not output coverage reports, oracles, or traceability matrices in this stage.
- Do not treat transient messages as states unless the message represents a persistent observable state.
- Do not invent implementation-only states without code evidence.
- Do not invent routes, handlers, functions, database tables, or exception names.
- Keep state IDs, transition IDs, sequence IDs, and test case IDs stable and table-friendly.

## Output Validation Checklist

Before returning JSON, verify:

- the root object contains only the four required tables
- every required table is present, even if short
- every transition references modeled states
- every sequence uses the selected coverage criterion
- every white-box test case has an executable operation and expected state assertion
- no oracle, coverage report, traceability matrix, defect, or execution-result fields are present
