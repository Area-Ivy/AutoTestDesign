---
name: coverage-item-generation
description: Identify atomic coverage items and mappings from generated black-box test cases.
---

# Coverage Identification

## Goal

Identify coverage items after initial black-box test case generation, then map each coverage item back to the source black-box test case IDs.

This skill runs after `black-box-test-design` in the default AutoTestDesign workflow.

## Inputs

Use `black_box_test_cases` as the authoritative input.

You may use `structured_requirements` and `risk_analysis` only as context for requirement IDs, risk IDs, and wording.

Black-box test cases do not contain coverage IDs. Do not require or invent `coverage_item_id` inside black-box rows.

## Dependency Contract

Required input:

- `black_box_test_cases`

Optional context:

- `structured_requirements`
- `risk_analysis`

Forbidden dependencies:

- detailed test cases
- test oracle results
- execution logs
- defect reports
- legacy coverage fields in black-box rows

If a black-box row contains legacy coverage fields, ignore those fields and derive coverage only from case behavior, technique, requirement ID, risk ID, and expected result.

## Identification Rules

Create atomic coverage items from the behavior represented by each black-box case.

Use ISO/IEC/IEEE 29119-4 technique labels:

- `EP-###` for Equivalence Partitioning
- `BV-###` for Boundary Value Analysis
- `DT-###` for Decision Table Testing

Keep compatible coverage IDs as `CI-###`.

When one black-box case represents multiple atomic classes or boundary values, split it into multiple coverage items and map each item to the same source black-box case ID.

## Atomic Coverage Rules

A coverage item is atomic when it can be verified by one clear observation, such as:

- one equivalence class
- one boundary value or boundary side
- one decision-table condition/action combination
- one authorization state
- one validation outcome
- one object-existence state
- one state-changing business rule

Split a black-box case into multiple coverage items when it contains:

- multiple input classes
- multiple boundary values
- multiple condition/action combinations
- multiple independent expected outcomes
- both allowed and rejected behavior

Do not split into detailed execution steps. Detailed steps belong to `detailed-test-generation`.

## Mapping Rules

- Every coverage item must map to at least one source black-box `case_id`.
- `source_test_case_ids` and `coverage_mappings.test_case_ids` must be derived from real black-box case IDs.
- If multiple black-box cases cover the same atomic point, one coverage item may map to multiple case IDs.
- Do not create coverage items for behavior not represented by any black-box case.
- Keep `coverage_status` as `Covered` only when the coverage item is mapped to at least one real source case.

## Labeling Rules

- Use `CI-###` for `coverage_id`, stable in generated order.
- Use `EP-###`, `BV-###`, or `DT-###` for `coverage_label`, based on the source case technique.
- Keep the same technique in `method` and `coverage_mappings.technique`.
- `coverage_dimension` should explain the testing dimension, such as input class, boundary, rule combination, access state, or validation outcome.

## Output Contract

Return JSON only. The root object must contain:

- `coverage_items`
- `coverage_mappings`

It may also echo `black_box_test_cases`, but echoed black-box rows must not contain `coverage`, `coverage_item_id`, or `coverage_item_ids`.

Return only the canonical fields listed below. The backend may add compatibility aliases such as `id`, `requirement_id`, `risk_id`, `test_point`, `suggested_test_method`, and `linked_test_cases`; do not emit those aliases yourself.

Each `coverage_items` row must contain exactly:

- `coverage_id`
- `coverage_label`
- `coverage_item`
- `method`
- `requirement`
- `risk`
- `source_test_case_ids`
- `coverage_dimension`
- `coverage_status`

Each `coverage_mappings` row must contain exactly:

- `coverage_id`
- `coverage_label`
- `test_case_ids`
- `technique`
- `coverage_status`

## Output JSON Shape

```json
{
  "coverage_items": [
    {
      "coverage_id": "CI-001",
      "coverage_label": "DT-001",
      "coverage_item": "Authentication state x request target x HTTP method access rule",
      "method": "Decision Table Testing",
      "requirement": "QA-FR-01",
      "risk": "QA-R-001",
      "source_test_case_ids": ["TC-BB-003"],
      "coverage_dimension": "Access decision table",
      "coverage_status": "Covered"
    }
  ],
  "coverage_mappings": [
    {
      "coverage_id": "CI-001",
      "coverage_label": "DT-001",
      "test_case_ids": ["TC-BB-003"],
      "technique": "Decision Table Testing",
      "coverage_status": "Covered"
    }
  ]
}
```

## Quality Rules

- Coverage items must be specific and testable.
- Preserve requirement IDs, risk IDs, and source black-box case IDs exactly.
- Every coverage item must map to at least one real source black-box case ID.
- Use `Covered` for coverage items that are designed and mapped to source black-box cases.
- Do not output detailed test cases, oracles, execution results, or prose.
- Do not mutate the black-box test case schema.
- Do not use source case IDs that are not present in `black_box_test_cases`.
- Do not leave `source_test_case_ids` empty.
- Do not create broad coverage items such as "test authentication" when separate atomic states are visible.

## Output Validation Checklist

Before returning JSON, verify:

- the root object contains `coverage_items` and `coverage_mappings`
- every coverage item has exactly the required fields
- every coverage mapping has exactly the required fields
- each coverage ID appears exactly once in `coverage_items`
- each coverage ID appears in `coverage_mappings`
- all mapped test case IDs exist in input black-box cases
- echoed black-box rows, if any, contain no coverage fields
- every `coverage_items.source_test_case_ids` and every `coverage_mappings.test_case_ids` value is copied from an input `black_box_test_cases.case_id`

## Regeneration Contract

- If `regeneration_context.feedback` is provided, revise the generated result according to that advice while preserving the original output schema.
- Use `regeneration_context.previous_result` only as the prior version to improve from.
- Do not invent unsupported requirements, IDs, behavior, coverage links, or source test case IDs to satisfy the feedback.
- Keep existing IDs stable where possible unless the feedback explicitly asks to split, merge, remove, or add items.
