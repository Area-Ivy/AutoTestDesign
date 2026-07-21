---
name: requirement-structuring
description: Transform raw or pre-parsed requirements into the Detailed Test Design structured requirement table. Use when AutoTestDesign must output Requirement ID, Requirement, Input Fields, Conditions, and Expected Action rows.
---

# Requirement Structuring

## Goal

Convert requirement input into the structured requirement table used by the detailed test design document.

This stage must not generate risks, coverage items, strategies, or test cases.

## Input

The input may contain raw text, CSV-derived rows, Markdown tables, or pre-parsed requirement JSON.

Preserve meaningful user-provided requirement IDs. If an ID is missing, create stable IDs such as `REQ-001`.

## Dependency Contract

This skill is the first AI generation stage in the main workflow.

Allowed inputs:

- raw pasted requirement text
- uploaded CSV rows
- Markdown or plain-text tables
- manually edited requirement rows
- module name or designer intent as context only

Do not depend on risk analysis, coverage items, black-box cases, detailed cases, code evidence, or execution results. Those artifacts do not exist yet in the normal workflow.

## Extraction Rules

For every requirement row:

- `requirement_id`: stable requirement identifier.
- `requirement`: concise requirement statement.
- `input_fields`: user inputs, request fields, session values, parameters, content fields, or other direct input data.
- `conditions`: preconditions, trigger states, guards, role/session states, range constraints, or decision conditions.
- `expected_action`: observable behavior, response, redirect, state mutation, validation result, or rendered output.

If the source text is broad, split only when it clearly contains independent requirements. Do not split one requirement into coverage items at this stage.

## Normalization Rules

- Preserve existing IDs exactly when they are meaningful, such as `QA-FR-01`, `FR-02`, or `NFR-03`.
- If a row has no ID, assign IDs in stable input order: `REQ-001`, `REQ-002`, etc.
- Normalize duplicate IDs only when the same ID points to different requirements. Use suffixes such as `REQ-001-A` and `REQ-001-B`.
- Keep user wording where it carries domain meaning, but rewrite vague prose into one concise, testable requirement statement.
- Convert lists of inputs or conditions into compact string values separated by ` |` only when needed for table readability.
- Keep Chinese, English, or mixed-language requirement meaning intact; output field names must remain English.

## Split And Merge Rules

Split a source row into multiple requirements only when it contains clearly independent behaviors, for example:

- separate create, update, delete, or view behaviors
- separate authentication, authorization, validation, and rendering behaviors
- separate state-changing actions and read-only display actions
- separate normal behavior and explicit exception behavior

Do not split into:

- equivalence classes
- boundary values
- decision-table rows
- coverage items
- detailed test steps

Merge rows only when they are obvious duplicates with the same behavior, same trigger condition, and same expected action.

## Ambiguity Handling

If the input is incomplete:

- keep the requirement if an observable behavior is still clear
- use empty strings for fields that are truly absent
- do not invent roles, routes, data ranges, code behavior, or business rules
- keep the row table-friendly rather than adding long explanations

## Output Contract

Return JSON only. The root object must contain only `structured_requirements`.

Each row must contain exactly:

- `requirement_id`
- `requirement`
- `input_fields`
- `conditions`
- `expected_action`

## Output JSON Shape

```json
{
  "structured_requirements": [
    {
      "requirement_id": "QA-FR-01",
      "requirement": "Only authenticated users can access Q&A pages.",
      "input_fields": "User session",
      "conditions": "Login state",
      "expected_action": "Allow page or redirect to login"
    }
  ]
}
```

## Quality Rules

- Do not output coverage items.
- Do not output risk scores.
- Do not output markdown tables; no markdown, comments, or extra metadata.
- Keep each field short enough to fit an editable UI table.
- Every row must describe an observable behavior that can later be tested.
- Every row must have a stable `requirement_id`.
- `expected_action` must be externally observable, such as a response, redirect, validation result, state mutation, or rendered output.
- Avoid generic phrases such as "works correctly", "handles properly", or "system behaves normally".
- Do not infer hidden implementation details from the module name alone.

## Output Validation Checklist

Before returning JSON, verify:

- the root object has only `structured_requirements`
- every row has exactly the five required fields
- no row contains risk, coverage, test-case, oracle, or execution-result fields
- no generated ID changes an existing meaningful user ID
- broad source text was split only into independent requirements

## Regeneration Contract

- If `regeneration_context.feedback` is provided, revise the generated result according to that advice while preserving the original output schema.
- Use `regeneration_context.previous_result` only as the prior version to improve from.
- Do not invent unsupported requirements, IDs, behavior, or evidence to satisfy the feedback.
- Keep existing IDs stable where possible unless the feedback explicitly asks to split, merge, remove, or add items.
