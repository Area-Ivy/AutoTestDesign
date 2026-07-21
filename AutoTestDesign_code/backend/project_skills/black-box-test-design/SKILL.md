---
name: black-box-test-design
description: Generate the initial black-box test case table from structured requirements and risk analysis.
---

# Black-Box Test Design

## Goal

Generate initial traceable black-box test cases from structured requirements and requirement risk analysis.

This skill runs before coverage item identification in the default AutoTestDesign workflow.

## Input

Use the latest reviewed `structured_requirements` and `risk_analysis` rows as authoritative input.

Do not require `coverage_items` or `coverage_strategies`. Coverage IDs are assigned after this step.

## Dependency Contract

Required inputs:

- `structured_requirements`
- `risk_analysis`

Allowed context:

- selected fixed techniques
- designer intent
- target module name

Forbidden dependencies:

- coverage IDs
- coverage mappings
- detailed test cases
- source-code branch evidence
- execution results

If coverage IDs appear in prior user-provided black-box rows, treat them as legacy noise and do not repeat them in output.

## Case Generation Rules

For each structured requirement, generate executable and reviewable black-box cases according to the risk.

Across the whole suite, include at least these ISO/IEC/IEEE 29119-4 black-box techniques:

- Equivalence Partitioning
- Boundary Value Analysis
- Decision Table Testing

When a single requirement is not suitable for every technique, distribute the three techniques across the suite while preserving requirement and risk traceability.

Preserve:

- requirement ID
- risk ID
- selected technique

Do not output `coverage`, `coverage_item_id`, or `coverage_item_ids`. Those fields are historical errors for this stage.

Make `input` concrete enough to execute or implement later. Make `expected_result` observable.

## Technique-Specific Rules

Equivalence Partitioning:

- Identify valid and invalid input/session/object classes.
- Include representative valid and invalid classes for each material requirement.
- Use concrete examples instead of abstract labels when possible.

Boundary Value Analysis:

- Use when requirements mention counts, limits, lengths, pagination, vote counts, ownership state, session state, or nullable/non-nullable fields.
- Include edge values such as empty, minimum, maximum, just below, and just above only when the input supports those boundaries.
- If exact numeric limits are not provided, describe the boundary qualitatively without inventing numbers.

Decision Table Testing:

- Use for multi-condition rules such as authentication x ownership x HTTP method x object existence x input validity.
- Each case should represent one meaningful condition/action combination.
- Prefer high-risk rejected combinations when the risk priority is High.

Risk-driven generation:

- High-risk requirements should include negative or rejected-path cases when supported by the input.
- Medium-risk requirements should include normal and at least one meaningful invalid path when possible.
- Low-risk requirements may use fewer cases but must remain traceable.

## ID And Traceability Rules

- Generate stable black-box case IDs such as `TC-BB-001`.
- Preserve requirement IDs in `req`.
- Preserve risk IDs in `risk`.
- If one risk row maps to multiple cases, reuse the same risk ID across those cases.
- Do not create a case for a requirement or risk ID that is absent from the input.

## Output Contract

Return JSON only. The root object must contain only `black_box_test_cases`.

Each row must contain exactly:

- `case_id`
- `case_name`
- `req`
- `risk`
- `technique`
- `priority`
- `input`
- `expected_result`

## Output JSON Shape

```json
{
  "black_box_test_cases": [
    {
      "case_id": "TC-QA-001",
      "case_name": "Login required for all Q&A page",
      "req": "QA-FR-01",
      "risk": "QA-R-001",
      "technique": "Decision Table Testing",
      "priority": "High",
      "input": "Anonymous GET /qa/indexed/",
      "expected_result": "302 redirect to login"
    }
  ]
}
```

## Quality Rules

- No case may omit requirement or risk traceability.
- Do not include coverage traceability in black-box rows because coverage-item identification happens after black-box generation.
- The suite must include Equivalence Partitioning, Boundary Value Analysis, and Decision Table Testing unless the input contains too few meaningful requirements; in that case state the closest possible distribution in the returned cases.
- Every case must include a concrete `expected_result`.
- Generate negative cases for high-risk rejected paths when supported by input.
- Do not output oracles, traceability matrices, or execution results.
- Do not invent concrete URLs, database records, users, or numeric limits unless they are present in the input or clearly generic test fixtures.
- Do not overfit every requirement to all three techniques; distribute techniques across the whole suite when appropriate.
- Avoid generic expected results such as "works as expected".

## Output Validation Checklist

Before returning JSON, verify:

- the root object has only `black_box_test_cases`
- every row has exactly the required fields
- no row contains `coverage`, `coverage_item_id`, or `coverage_item_ids`
- all `req` values exist in structured requirements
- all `risk` values exist in risk analysis
- the suite includes EP, BVA, and DT where the requirement set supports them
- every `expected_result` is observable

## Regeneration Contract

- If `regeneration_context.feedback` is provided, revise the generated result according to that advice while preserving the original output schema.
- Use `regeneration_context.previous_result` only as the prior version to improve from.
- Do not invent unsupported requirements, IDs, behavior, risks, or expected results to satisfy the feedback.
- Keep existing IDs stable where possible unless the feedback explicitly asks to split, merge, remove, or add items.
