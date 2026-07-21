---
name: test-oracle-generation
description: Generate test oracles and expected results for FR5.0. Use when AutoTestDesign must synthesize expected results from actual source code analysis for given requirements, test methods, and concrete test data.
---

# Test Oracle Generation

## Goal

For each given requirement-based oracle request, derive the correct expected_result by analyzing the actual source code in the workspace. Do NOT guess behavior purely from requirements — cross-reference each requirement and the provided test_data against the real implementation.

## Dependency Contract

Required inputs:

- requirement information
- one or more manually supplied oracle requests, each centered on a requirement_id and concrete test_data
- concrete test data or test steps when available
- current workspace source code

Optional inputs:

- coverage item IDs
- selected test method
- state-model context

This skill is intentionally excluded from the regeneration-with-advice feature in the UI. Oracle generation should remain source-evidence driven, not preference-driven.

## Source Code Analysis Workflow

For each test case, follow this workflow:

1. Locate the source file(s) relevant to its requirement_id, requirement text, concrete test_data, and test_steps using bash tools. Use coverage_item_id or test_case_id only when they are supplied as legacy hints.
2. Read the code logic (controllers, services, models, middleware, validators, route definitions) that matches the test_data and test_steps.
3. Determine the actual observable output the code produces: HTTP status, redirect, message, token, session, DB change, exception, etc.
4. Write the expected_result as a precise, assertion-ready description of what the code actually does.
5. Write the oracle_basis citing the exact file path, function name, AND the supporting requirement.
6. Set confidence based on code clarity.
7. Set review_required only when both code AND requirement are ambiguous.

## Evidence Search Rules

Use the requirement ID, requirement text, route/action names, model names, and test data keys to locate relevant implementation code. Test case IDs and coverage item IDs are secondary legacy hints only.

Inspect in this order when available:

1. route definitions or URL mappings
2. controllers, views, handlers, or API endpoints
3. validators and form/request parsing
4. services or business logic
5. models and database mutations
6. middleware, authentication guards, authorization checks
7. configuration affecting redirects, status codes, messages, or feature behavior

If multiple files determine the behavior, cite the most decisive file and function first, then mention supporting files.

## Inspection Targets

Inspect these types of files in the workspace:
- controllers / route handlers
- services / business logic
- models / data access
- middleware / guards
- validators
- configuration files

## Oracle Generation Rules

For each test case, generate an expected result that is:
- specific and observable
- derived from the actual code behavior (not just requirement text)
- verifiable and assertion-ready
- consistent with the test data

The expected result may describe:
- response status (HTTP code)
- validation message text
- state change (session, account, token)
- generated token or no token
- redirect target
- access decision (allow/deny)
- database effect
- error response body

Avoid: "works correctly", "behaves normally", "error occurs", "success".

## Code-Vs-Requirement Conflict Rules

- If code and requirement agree, expected result follows the code and cites the supporting requirement.
- If code differs from the requirement, expected result must describe actual code behavior and `oracle_basis` must mention the mismatch.
- If code is missing but the requirement is clear, confidence must be Low or Medium and `review_required` should be true when the missing code prevents assertion confidence.
- Do not rewrite requirements or test cases to hide a mismatch.

## Oracle Basis Rules

oracle_basis must cite both:
- Exact source file path and function/method name that determines the behavior
- The supporting requirement ID and its relevant condition/expected_action

Format example: "Source code at auth/login.py:42 checks user.status == 'deleted' and raises LoginRejected; FR-10 also states deleted users cannot log in."

## Confidence Rules

- High: the code is unambiguous and directly implements the expected behavior
- Medium: the code is partially ambiguous or the requirement wording differs slightly from implementation
- Low: you must infer behavior because code evidence is insufficient or missing

Set review_required=true only when BOTH the code AND the requirement are ambiguous.

## Test Data Rules

- Preserve concrete test data from the input.
- If test data is a dictionary or list, keep the meaningful keys and values.
- Do not invent usernames, IDs, payloads, routes, tokens, or database records unless they are explicitly generic placeholders required to explain the assertion.
- If concrete data is insufficient, state the missing data in `oracle_basis` and lower confidence.

## Output Contract

Return JSON only. The root object must contain only: test_oracles.

Each oracle must contain exactly:
- id
- test_case_id (empty string for direct requirement/test-data oracle requests)
- requirement_id
- coverage_item_id (empty string when no coverage item was supplied)
- test_data
- expected_result
- oracle_basis
- confidence (High, Medium, or Low)
- review_required (true/false)

## Quality Gates

- Generate one oracle per input oracle request.
- Do not invent expected behavior not supported by implementation or requirements.
- Every oracle_basis must reference a real source file path or function.
- Every expected_result must be assertion-ready.
- Every oracle must preserve requirement IDs. Preserve test case and coverage IDs only when supplied; for direct requirement/test-data requests, set them to empty strings and do not invent IDs such as DIRECT-INPUT.
- Do not output test cases, coverage items, traceability matrices, or execution results.
- Do not claim a test passed or failed.

## Output Validation Checklist

Before returning JSON, verify:

- the root object has only `test_oracles`
- every oracle has exactly the required fields
- every input test case has one oracle
- `oracle_basis` cites source evidence and requirement support
- `confidence` is one of `High`, `Medium`, or `Low`
- `review_required` is a boolean
