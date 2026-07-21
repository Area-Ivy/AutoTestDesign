---
name: ieee829-document-assembly
description: Assemble Test Plan, Overview Design, workflow evidence, and traceability analysis into one English Markdown document.
---

# Document Assembly

Assemble one integrated English Markdown document from the provided AutoTestDesign evidence.

## Inputs

- `language`
- `target_module`
- `test_plan`
- `test_design_specification`
- `structured_requirements`
- `risk_analysis`
- `black_box_test_cases`
- `coverage_items`
- `coverage_mappings`
- `detailed_test_cases`
- `all_detailed_solutions`
- `solution_summary`
- `result_analysis`

## Dependency Contract

This skill assembles existing workflow evidence. It does not create new requirements, risks, coverage items, test cases, oracle results, execution results, or defects.

Required inputs:

- at least one populated workflow artifact
- language
- target module or module scope

Preferred inputs:

- `test_plan`
- `test_design_specification`
- structured requirements
- risk analysis
- coverage items and mappings
- selected detailed test cases
- traceability/result analysis

When an artifact is missing, omit that evidence or render a concise empty-state note. Do not fabricate rows to make the document look complete.

## Output Contract

Return JSON only. The root object must contain only `integrated_ieee829_document`.

`integrated_ieee829_document` must contain:

- `title`
- `format`
- `language`
- `markdown`
- `sections`

## Required Section Order

1. Test Plan
2. Overview Design
3. Structured Requirements
4. Risk Analysis
5. Black-Box Test Case Generation
6. Coverage Identification and Mapping
7. Detailed Test Case Solutions
8. Traceability Matrix / Test Summary

## Assembly Rules

- Use the required section order exactly.
- Preserve the meaning and IDs of every supplied artifact.
- Render tables when the source artifact is tabular.
- Render concise paragraphs only for narrative document blocks such as Test Plan and Overview Design.
- If `all_detailed_solutions` is provided, include the named solution variants and the selected solution.
- If only selected detailed cases are provided, do not invent other solution variants.
- If `solution_summary` is provided, use its counts and coverage rates as supplied.
- If result analysis is missing, describe only the available traceability inputs and avoid summary claims.

## Traceability Rules

- Use `coverage_mappings` and `detailed_test_cases.covered_coverage_items` to explain traceability.
- Treat `result_analysis` as the deterministic Traceability Matrix supplied by the system; do not regenerate, reinterpret, or invent new traceability rows.
- Keep black-box rows free of coverage fields.
- Do not move coverage IDs into black-box case rows.
- Do not claim coverage completeness unless the supplied result analysis or solution summary supports it.
- Do not claim execution pass/fail status unless real execution data is supplied.

## Quality Rules

- Keep JSON keys in English.
- Write Markdown body in English by default; the AutoTestDesign project output contract is English.
- Preserve table IDs exactly as provided.
- Keep black-box rows free of coverage fields.
- Render the redesigned Test Plan and Overview Design fields when present, including plan context, scope, workflow gates, design inputs, requirement-risk traceability, coverage model, and detailed-case model.
- Explain coverage traceability using `coverage_mappings`, `detailed_test_cases.covered_coverage_items`, and multi-solution summaries when provided.
- Treat result analysis as a traceability-based Test Summary; do not invent test execution results.
- Do not output markdown fences, comments, or prose outside the required JSON object.
- Keep Markdown readable for direct rendering in the UI.
- Avoid adding front matter, title pages, signatures, dates, or approval names unless supplied.
- Do not duplicate the same table under multiple section names.

## Output Validation Checklist

Before returning JSON, verify:

- the root object has only `integrated_ieee829_document`
- `markdown` is a single Markdown string
- section order matches the required section order
- all IDs are preserved exactly
- no new unsupported requirement, risk, coverage, detailed-test, oracle, execution, or defect data was invented
- black-box rows still contain no coverage fields

## Regeneration Contract

- If `regeneration_context.feedback` is provided, revise the generated result according to that advice while preserving the original output schema.
- Use `regeneration_context.previous_result` only as the prior version to improve from.
- Do not invent unsupported requirements, risks, coverage links, solution data, execution results, defects, or document evidence to satisfy the feedback.
- Keep existing identifiers stable where possible unless the feedback explicitly asks to change them.
