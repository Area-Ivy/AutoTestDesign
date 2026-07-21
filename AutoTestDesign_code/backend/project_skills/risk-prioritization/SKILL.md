---
name: risk-prioritization
description: Generate the requirement-level risk analysis table from structured requirements. Use when AutoTestDesign must output Risk ID, Requirement, Area, Requirement-Derived Risk Statement, L, I, Score, Priority, and Design Response.
---

# Risk Prioritization

## Goal

Analyze each structured requirement and produce the risk analysis table used before coverage item generation.

This skill must derive risk from the provided requirement rows. It must not use downstream coverage items, black-box cases, detailed cases, execution logs, or defect reports as if they already exist.

## Input Dependency Contract

Required input:

- `structured_requirements`

Optional context:

- module name
- designer intent
- previously reviewed IDs from the same requirement set

Do not require raw requirements once structured rows are provided. Treat the structured table as authoritative.

## Scoring Model

Use `Score = L * I`.

- `L` likelihood: integer 1-5.
- `I` impact: integer 1-5.
- `Priority`: `High` for score >= 15, `Medium` for score 8-14, `Low` for score <= 7.

Increase likelihood for common workflows, public entry points, repeated actions, and historically fragile behavior.

Increase impact for authentication, authorization, state integrity, security, data loss, accepted-answer state, vote integrity, and unsafe content.

## Risk Taxonomy

Use a concise `area` value. Prefer one of these categories when applicable:

- Authentication
- Authorization
- Input Validation
- State Integrity
- Data Integrity
- Business Rule
- Navigation
- Rendering
- Security
- Error Handling
- Boundary Handling
- Workflow Consistency

If none fits, use a short domain-specific area rather than a vague area such as `General`.

## Row Generation Rules

- Generate at least one risk row for every structured requirement.
- Generate more than one risk row only when the requirement has clearly different failure modes, such as validation failure and authorization failure.
- Preserve the requirement ID exactly in the `requirement` field.
- Use stable risk IDs in input order, such as `QA-R-001`.
- If a requirement already has a stable risk ID in the previous result during regeneration, keep it unless the feedback asks for a split, merge, deletion, or addition.
- `risk_statement` must describe a concrete failure mode, not the desired behavior.
- `design_response` must describe how later test design should respond, such as prioritizing negative paths, boundary values, decision combinations, or state checks.

## Scoring Calibration

Likelihood guidance:

- 5: very common path, public entry point, repeated operation, or many variants
- 4: common user workflow or frequently combined condition
- 3: normal workflow with moderate exposure
- 2: uncommon path or limited role/state
- 1: rare administrative or exceptional path

Impact guidance:

- 5: authentication, authorization, data corruption, security exposure, irreversible state, or critical workflow break
- 4: wrong business decision, lost user action, accepted-answer/vote/state inconsistency, or serious validation failure
- 3: incorrect display, incomplete workflow, or recoverable data issue
- 2: minor inconsistency with easy recovery
- 1: cosmetic or low-risk behavior

## Output Contract

Return JSON only. The root object must contain only `risk_analysis`.

Each row must contain exactly:

- `risk_id`
- `requirement`
- `area`
- `risk_statement`
- `likelihood`
- `impact`
- `score`
- `priority`
- `design_response`

## Output JSON Shape

```json
{
  "risk_analysis": [
    {
      "risk_id": "QA-R-001",
      "requirement": "QA-FR-01",
      "area": "Authentication",
      "risk_statement": "Unauthenticated users may access Q&A pages or state-changing Q&A actions.",
      "likelihood": 3,
      "impact": 5,
      "score": 15,
      "priority": "High",
      "design_response": "Use login-required redirect and rejected-request checks."
    }
  ]
}
```

## Quality Rules

- Every structured requirement must have at least one risk row.
- Preserve requirement IDs exactly.
- Keep risk IDs stable and table-friendly.
- Do not output coverage items or test cases.
- Do not output execution status, pass/fail results, defects, or production incident claims.
- Do not inflate every risk to High; use the scoring model consistently.
- Use integer `likelihood`, `impact`, and `score` values.
- Ensure `priority` matches the score thresholds.
- Ensure `design_response` can guide later coverage and test-case generation.

## Output Validation Checklist

Before returning JSON, verify:

- the root object has only `risk_analysis`
- each row has exactly the required fields
- every input requirement ID appears in at least one risk row
- `score` equals `likelihood * impact`
- `priority` matches the configured score bands
- no downstream artifact fields are present

## Regeneration Contract

- If `regeneration_context.feedback` is provided, revise the generated result according to that advice while preserving the original output schema.
- Use `regeneration_context.previous_result` only as the prior version to improve from.
- Do not invent unsupported requirements, IDs, behavior, risk evidence, or code evidence to satisfy the feedback.
- Keep existing IDs stable where possible unless the feedback explicitly asks to split, merge, remove, or add items.
