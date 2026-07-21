---
name: coverage-analysis
description: Analyze traceability and coverage completeness from coverage items, coverage mappings, and detailed test cases.
---

# Coverage Analysis

## Goal

Produce an assessor-readable result analysis for the reviewed six-step workflow.

This skill answers:

- Which coverage items are covered?
- Which black-box and detailed tests provide evidence?
- Which EP/BV/DT techniques are represented?
- Which coverage items remain uncovered?
- What concrete improvement should the designer make next?

## Inputs

Use the main workflow evidence:

- reviewed `coverage_items`
- `coverage_mappings`
- `detailed_test_cases`
- requirement IDs, risk IDs, coverage IDs, and coverage labels

Coverage status must be based on explicit `coverage_mappings` and `detailed_test_cases.covered_coverage_items`, not loose similarity.

Do not require black-box test cases to contain coverage IDs. In this workflow, black-box rows do not contain `coverage`, `coverage_item_id`, or `coverage_item_ids`.

## Status Rules

Use exactly these statuses:

- `Covered`
- `Partially Covered`
- `Uncovered`

Mark an item `Covered` only when the exact coverage ID appears in `coverage_mappings` and/or in `detailed_test_cases.covered_coverage_items`.

Mark an item `Partially Covered` when:

- a linked detailed test covers only part of the coverage item
- a boundary item lacks concrete boundary data
- a decision item lacks a meaningful condition combination
- the expected result is too vague for assertion

Mark an item `Uncovered` when no coverage mapping and no detailed test references the coverage ID.

Do not mark a coverage item covered merely because another item under the same requirement is covered.

## Traceability Rules

Each traceability row must preserve:

- `requirement_id`
- `coverage_item_id`
- `coverage_label`
- `test_method`
- `test_case_ids`
- `detailed_test_case_ids`
- `coverage_status`
- `test_point` when available

If several tests cover one item, join IDs with ` | `.

If no test covers one item, use `None` or an empty string consistently for `test_case_ids` and `detailed_test_case_ids`.

## Output Contract

Return JSON only.

The root object must contain exactly:

- `coverage_summary`
- `technique_summary`
- `coverage_gaps`
- `mapping_matrix`
- `traceability_rows`
- `result_summary`

`coverage_summary` must include:

- `total_coverage_items`
- `covered_coverage_items`
- `uncovered_coverage_items`
- `coverage_rate`
- `black_box_test_cases`
- `detailed_test_cases`

Each `coverage_gaps` item must include:

- `coverage_id`
- `coverage_label`
- `coverage_item`
- `method`
- `requirement`

Each `mapping_matrix` item must include:

- `coverage_id`
- `coverage_label`
- `technique`
- `requirement_id`
- `test_case_ids`
- `detailed_test_case_ids`
- `coverage_status`

## Quality Gates

- Every coverage item must appear in exactly one traceability row.
- Every gap must reference a real coverage ID.
- Suggested actions must be concrete enough for the designer to add or revise a row in the editable tables.
- Do not infer coverage from black-box rows that lack mappings.
- Do not output prose outside JSON.
