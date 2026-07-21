---
name: code-white-box-test-design
description: Generate code-level white-box test artifacts from the actual implementation for FR4.0. Use when AutoTestDesign must inspect the current Claude Code workspace, identify real branches, guards, exceptional paths, and execution paths, then produce traceable white-box test artifacts.
---

# Code White Box Test Design

## Goal

Inspect the actual implementation in the current workspace and derive code-level white-box test artifacts.

This module is not requirement-only modeling.

It must use the real code in the current Claude Code workspace as evidence.

## Required Behavior

When this skill is used:

1. Inspect relevant files in the current workspace directly.
2. Identify implementation-level branches, guards, exceptional paths, and execution paths.
3. Map those findings back to requirement IDs and reviewed coverage items.
4. Produce traceable white-box test artifacts that a designer can review and edit.
5. Explain how each path can be forced and what assertion proves it was executed.

## Evidence Rules

Derive artifacts from actual code evidence such as:

- controller or route handlers
- service-layer conditionals
- validation branches
- authentication and authorization guards
- retry and lockout logic
- token or session issuance paths
- exception and error-handling branches
- stateful workflow transitions implemented in code

Do not invent code paths that are not supported by the implementation.

If a reviewed white-box coverage item lacks enough code evidence, do not fabricate a test artifact. Prefer omitting it or marking the need for designer review through the surrounding workflow.

## Output Contract

Return JSON only.

The root object must contain only:

- `white_box_test_artifacts`

Each artifact must contain exactly these fields:

- `id`
- `requirement_id`
- `related_coverage_items`
- `source_file`
- `source_symbol`
- `branch_or_path`
- `code_evidence`
- `test_steps`
- `expected_result`
- `test_priority`

## Artifact Meaning

Each row answers:

- where in code the behavior lives
- what branch or path should be covered
- why that branch matters
- how to exercise it
- what result should be observed

## Output Quality Rules

- `source_file` should be a real workspace-relative file path when possible.
- `source_symbol` should name the function, method, handler, or logical unit under test.
- `branch_or_path` should describe the concrete branch, guard, or execution path.
- `code_evidence` should briefly explain the implementation clue that justifies the artifact.
- `test_steps` should be concise, executable steps that force the branch or path.
- `expected_result` should include an observable assertion such as status, redirect, state mutation, session/token creation, exception path, or returned error.
- `test_priority` must be `High`, `Medium`, or `Low`.

## Quality Gates

- Every artifact must reference at least one reviewed white-box coverage item when possible.
- Every artifact must be grounded in actual source evidence.
- Avoid generic statements such as "test validation branch"; name the concrete branch.
- Do not output prose outside JSON.
