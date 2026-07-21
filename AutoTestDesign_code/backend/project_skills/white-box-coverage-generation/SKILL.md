---
name: white-box-coverage-generation
description: Inspect the current Claude Code workspace and generate code-level white-box coverage items from real implementation branches, guards, validation paths, exceptions, state mutations, and control-flow paths.
---

# White Box Coverage Generation

## Goal

Generate white-box coverage items before generating white-box tests.

This skill must inspect the actual implementation in the current workspace. Requirement text alone is not enough.

Inspect the actual implementation before writing the final JSON response.

## Inspection Rules

Before producing JSON:

1. Locate relevant source files in the current workspace.
2. Inspect route handlers, controllers, services, validators, guards, data mutations, and exception handling.
3. Match implementation behavior to structured requirements and reviewed black-box coverage items.
4. Derive white-box coverage items from real code evidence.

Use source evidence such as:

- `if`, `elif`, `else`, `switch`, or pattern-matching branches
- authentication or authorization guards
- validation checks
- retry and lockout counters
- session or token creation/removal
- state mutation
- exception and error response paths
- early returns
- loops or main control-flow paths

Do not invent unsupported code paths.

## Coverage Item Rules

Each item should describe one code-level thing to cover.

Good examples:

- password length validation branch rejects length below minimum
- deleted-user guard returns login rejection before session creation
- third failed-login branch increments counter and transitions account to locked
- protected route redirects when session is missing
- JSON request path returns 401 instead of HTML redirect

Bad examples:

- login code
- validate input
- security check
- route works

## Output Contract

Return JSON only.

The root object must contain only:

- `white_box_coverage_items`

Each coverage item must contain exactly:

- `id`
- `requirement_id`
- `source_file`
- `source_symbol`
- `branch_or_path`
- `coverage_dimension`
- `code_evidence`
- `test_priority`
- `linked_white_box_tests`
- `input_conditions`
- `expected_path_outcome`
- `risk_level`

`linked_white_box_tests` must start as an empty array.

`input_conditions` describes the input conditions needed to force the branch or path.

`expected_path_outcome` describes what should be observed when the path is taken.

`risk_level` is `High`, `Medium`, or `Low` and reflects the residual risk if this coverage item is not tested.

## Quality Gates

- `source_file` should be a real workspace-relative path.
- `source_symbol` should be a real function, handler, method, or module unit.
- `branch_or_path` must be concrete enough to generate a test.
- `code_evidence` must cite the code condition or implementation clue.
- Omit requirements for which no relevant implementation evidence can be found.
