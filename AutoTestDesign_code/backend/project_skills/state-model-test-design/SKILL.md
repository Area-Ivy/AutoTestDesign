---
name: state-model-test-design
description: Generate state-based behavior models and coverage-driven test sequences for FR4.0. Use when AutoTestDesign must model system behavior as states, transitions, events, and conditions, then generate optimized test sequences according to selected coverage criteria such as all-state coverage or all-transition coverage.
---

# State Model Test Design

## Goal

Generate a state-based behavior model from structured requirements and reviewed coverage items, then produce test sequences according to a selected coverage criterion.

The output supports FR4.0 white-box or model-based test design.

## Input

The input may include:

- `structured_requirements`
- `coverage_items`
- requirement descriptions
- conditions
- expected actions
- selected coverage criterion
- designer-edited states or transitions

Use the latest designer-reviewed requirements and coverage items as the authoritative source.

## Supported Coverage Criteria

Support the following criteria:

- `All-State Coverage`
- `All-Transition Coverage`
- `Main-Path Coverage`

If no criterion is specified, use `All-State Coverage` by default.

## State Extraction Rules

Identify states from:

- authentication states
- account states
- session states
- workflow states
- order or task lifecycle states
- any other explicit requirement-supported behavior states

Do not invent unsupported states.

## Transition Extraction Rules

A transition should include:

- source state
- event or action
- condition
- target state
- expected action

Generate transitions only when the requirement supports state change or state-dependent behavior.

## Sequence Generation Rules

Generate concise test sequences that satisfy the selected coverage criterion.

Prefer shorter sequences that cover more states or transitions.

Each generated sequence must contain:

- sequence ID
- covered states
- covered transitions
- sequence steps
- expected result
- test priority

## Designer Review Rules

The designer may:

- add states
- remove irrelevant states
- modify transitions
- change the coverage criterion
- regenerate test sequences
- manually edit generated sequences

Designer-edited content is authoritative.

## Output Contract

Return JSON only.

The root object must contain only:

- `state_test_models`

Each model must contain exactly these fields:

- `id`
- `requirement_id`
- `related_coverage_items`
- `states`
- `initial_state`
- `transitions`
- `coverage_criterion`
- `generated_sequences`

Each transition must contain exactly:

- `id`
- `from_state`
- `event`
- `condition`
- `to_state`
- `expected_action`

Each generated sequence must contain exactly:

- `id`
- `covered_states`
- `covered_transitions`
- `sequence_steps`
- `expected_result`
- `test_priority`
