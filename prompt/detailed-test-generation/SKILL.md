---
name: detailed-test-generation
description: Generate multi-solution detailed test cases from black-box cases, coverage items, and coverage mappings.
---

# Detailed Test Generation

## Goal

Generate executable detailed test cases after Coverage Identification.

This skill runs after:

1. Requirements
2. Risk
3. Black Box
4. Coverage

## Inputs

Use these workflow artifacts:

- `black_box_test_cases`
- `coverage_items`
- `coverage_mappings`
- `mode`
- `include_all_solutions`

Black-box rows do not contain coverage IDs. Coverage traceability is expressed only by `coverage_mappings` and `coverage_items`.

## Dependency Contract

Required inputs:

- `black_box_test_cases`
- `coverage_items`
- `coverage_mappings`
- selected `mode`

Optional input:

- `include_all_solutions`

Do not require legacy coverage fields on black-box rows. Do not require oracle rows, execution results, defects, or source-code branch evidence.

## Solution Modes

Supported modes:

- `solution1`, aliases `s1`
- `solution2`, aliases `s2`, `optimized`
- `solution3`, aliases `s3`, `isolated`
- `solution4`, aliases `s4`, `balanced`

Rules:

- Atomic Coverage Isolation (`solution1`): generate exactly one detailed test case for each atomic coverage item. Do not merge coverage items.
- Optimized Coverage Suite (`solution2`): merge compatible coverage items to reduce case count while covering 100% of coverage IDs.
- Maximum Isolation Suite (`solution3`): generate exactly one detailed test case for each atomic coverage item and explicitly state the highest-isolation strategy.
- Balanced Coverage Suite (`solution4`): group by requirement, interface, state, and input dimension to balance isolation and case count while covering 100% of coverage IDs.

Each detailed test case must:

- use the mapped source black-box case IDs from `coverage_mappings`
- use only `coverage_items.coverage_id` values in `covered_coverage_items`
- preserve requirement and risk intent through the title, steps, data, and expected result
- be executable or directly implementable by a tester
- use concrete preconditions, steps, test data, and observable expected results

## Solution Construction Rules

Atomic Coverage Isolation (`solution1`):

- Create one detailed test case per `coverage_items.coverage_id`.
- Each `covered_coverage_items` array must contain exactly one coverage ID.
- Use one or more mapped source black-box case IDs from `coverage_mappings`.

Optimized Coverage Suite (`solution2`):

- Merge coverage items only when they have compatible preconditions, actor role, interface, setup data, and expected observation path.
- Prefer fewer cases while preserving clear assertions.
- Do not merge allowed and rejected paths if their expected results would become ambiguous.

Maximum Isolation Suite (`solution3`):

- Create one detailed test case per `coverage_items.coverage_id`.
- Each title and `isolation_strategy` must explicitly identify Maximum Isolation Suite.
- Use this mode to maximize debugging precision, not to reduce count.

Balanced Coverage Suite (`solution4`):

- Group by requirement, risk, interface/action, state, and input dimension.
- Keep groups smaller than `solution2` when mixed risks or states would make diagnosis difficult.
- Preserve 100% coverage while balancing review effort and fault localization.

## ID And Traceability Rules

- Use stable IDs that include the solution mode, such as `DTC-QA-S4-001`.
- Every output case must have at least one `source_black_box_case_ids` entry.
- Source black-box IDs must come from `coverage_mappings.test_case_ids`.
- Every output coverage ID must exist in `coverage_items`.
- The union of all `covered_coverage_items` must equal the full set of input coverage IDs for every generated solution.
- If `include_all_solutions` is false, generate only the selected solution.

## Detailed Step Rules

- `preconditions` should define setup, actor, data state, and authentication state.
- `steps` should be ordered, executable tester actions.
- `test_data` should be concrete and sufficient for the steps.
- `expected_result` should include response, validation, state mutation, authorization decision, or rendered output as applicable.
- Merged cases must include separate observable assertions for each covered coverage item.

## Output Contract

Return JSON only.

The root object must contain:

- `detailed_test_cases`

When `include_all_solutions` is true, the root object must also contain:

- `selected_solution`
- `all_solutions`
- `solution_summary`

Each detailed test case must contain exactly:

- `test_case_id`
- `title`
- `source_black_box_case_ids`
- `covered_coverage_items`
- `preconditions`
- `steps`
- `test_data`
- `expected_result`
- `isolation_strategy`
- `priority`

Return only the canonical fields listed above. The backend may add compatibility aliases such as `id`, `coverage_item_id`, `requirement_id`, `test_method`, `test_priority`, and `execution_status`; do not emit those aliases yourself.

## Output JSON Shape

```json
{
  "selected_solution": "solution4",
  "detailed_test_cases": [
    {
      "test_case_id": "DTC-QA-S4-001",
      "title": "Balanced Coverage Suite detailed test for authentication pages",
      "source_black_box_case_ids": ["TC-BB-001"],
      "covered_coverage_items": ["CI-001", "CI-002"],
      "preconditions": ["The target application is running", "A valid user account exists"],
      "steps": ["Sign in as the test user", "Submit the specified Q&A request"],
      "test_data": {"request": "Concrete executable input"},
      "expected_result": "The system returns the observable expected result.",
      "isolation_strategy": "Balanced Coverage Suite: grouped with independently observable assertions.",
      "priority": "High"
    }
  ],
  "all_solutions": {
    "solution1": {"mode": "solution1", "name": "Atomic Coverage Isolation", "test_cases": []},
    "solution2": {"mode": "solution2", "name": "Optimized Coverage Suite", "test_cases": []},
    "solution3": {"mode": "solution3", "name": "Maximum Isolation Suite", "test_cases": []},
    "solution4": {"mode": "solution4", "name": "Balanced Coverage Suite", "test_cases": []}
  },
  "solution_summary": [
    {
      "mode": "solution4",
      "test_case_count": 1,
      "coverage_item_count": 2,
      "total_coverage_items": 2,
      "coverage_rate": 100.0,
      "average_coverage_density": 2.0,
      "isolation_level": "High"
    }
  ]
}
```

## Quality Rules

- Do not merge multiple coverage items into one detailed test case in Atomic Coverage Isolation.
- Do not merge multiple coverage items into one detailed test case in Maximum Isolation Suite.
- Optimized Coverage Suite and Balanced Coverage Suite may merge coverage items, but the union of `covered_coverage_items` must equal all `coverage_items.coverage_id` values.
- For merged modes, derive `source_black_box_case_ids` from `coverage_mappings.test_case_ids`; do not require legacy coverage fields on black-box rows.
- Do not omit any coverage item.
- Do not create detailed tests for coverage IDs that are not present in `coverage_items`.
- Do not add `coverage_item_id` to black-box rows.
- Do not output coverage items, mappings, or analysis reports.
- Do not output prose outside JSON.
- Do not create empty `source_black_box_case_ids`.
- Do not hide coverage gaps. If input mappings are insufficient, keep IDs valid and make the missing mapping explicit in the test case title or expected result only when schema permits; otherwise fail by returning valid cases for mapped items and no invented IDs.
- Do not use broad steps such as "perform the action" without concrete action detail.

## Solution Summary Rules

When `include_all_solutions` is true:

- `all_solutions` must contain exactly `solution1`, `solution2`, `solution3`, and `solution4`.
- `selected_solution` must equal the requested normalized mode.
- `detailed_test_cases` must be the same cases as `all_solutions[selected_solution].test_cases`.
- `solution_summary` must report case count, total coverage count, covered coverage count, coverage rate, average coverage density, and isolation level.
- The backend may recompute `solution_summary` from `all_solutions` and `coverage_items`; make the cases correct first, because generated summary numbers are not authoritative.

## Output Validation Checklist

Before returning JSON, verify:

- every detailed case has exactly the required fields
- all coverage IDs in detailed cases exist in input `coverage_items`
- all source black-box IDs come from `coverage_mappings`
- each solution covers every input coverage ID exactly at least once
- `solution1` and `solution3` contain one coverage ID per case
- `solution2` and `solution4` do not lose coverage when merging
- no black-box row schema is modified

## Regeneration Contract

- If `regeneration_context.feedback` is provided, revise the generated result according to that advice while preserving the original output schema.
- Use `regeneration_context.previous_result` only as the prior version to improve from.
- Do not invent unsupported coverage IDs, source black-box IDs, behavior, or expected results to satisfy the feedback.
- Keep existing IDs stable where possible unless the feedback explicitly asks to split, merge, remove, or add items.
