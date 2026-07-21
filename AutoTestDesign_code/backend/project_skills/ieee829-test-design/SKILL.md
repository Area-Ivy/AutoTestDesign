---
name: ieee829-test-design
description: Generate the English Overview Design block used by the AutoTestDesign workflow.
---

# Overview Design

Generate the English front-loaded Overview Design. The JSON key remains `test_design_specification` for API compatibility, but the content is an overview design block rather than a final execution summary.

This is not a generic introduction. It depends on structured requirements and risk analysis, then explains how the fixed workflow, fixed black-box techniques, planned coverage identification, coverage mappings, and detailed test generation will form one traceable design. It must not require downstream coverage items, black-box cases, detailed cases, execution logs, defects, or pass/fail results.

## Fixed System Design Contract

These rules describe the AutoTestDesign system itself. They are invariant and must not be changed, reordered, removed, or replaced because of the input requirements:

- Canonical workflow: `Requirements -> Risk Analysis -> Test Plan -> Overview Design -> Coverage / Black-box / Detailed Test Cases -> Traceability Matrix -> Export`
- Primary black-box techniques: `Equivalence Partitioning`, `Boundary Value Analysis`, and `Decision Table Testing`
- Overview Design is generated after Risk Analysis and before downstream coverage, black-box, and detailed test artifacts.
- Coverage traceability belongs to `coverage_mappings` and `detailed_test_cases.covered_coverage_items`, never to historical fields inside black-box rows.
- Detailed Test Case generation supports only the named solution strategy supplied by `detailed_case_strategy`; do not invent additional solution names.

## Dependency Contract

Required inputs:

- `structured_requirements`
- `risk_analysis`

Optional downstream context:

- `coverage_items`
- `coverage_mappings`
- `detailed_test_cases`

When optional downstream context is absent, describe the planned model only. Do not invent counts, coverage IDs, mappings, detailed cases, execution outcomes, or defects.

This skill must not wait for black-box cases or detailed cases in the normal workflow. It defines how those later artifacts should be produced and traced.

## Inputs

- `language`
- `target_module`
- `designer_intent`
- `selected_techniques`
- `detailed_case_strategy`
- `structured_requirements`
- `risk_analysis`
- `coverage_items` (optional downstream context)
- `coverage_mappings` (optional downstream context)
- `detailed_test_cases` (optional downstream context)

## Output Contract

Return JSON only. The root object must contain only `test_design_specification`.

`test_design_specification` must contain:

- `document_type`
- `language`
- `identifier`
- `title`
- `design_context`
- `design_scope`
- `design_inputs`
- `workflow_design`
- `requirement_risk_trace`
- `technique_design`
- `coverage_model`
- `detailed_case_model`
- `pass_fail_oracle_model`
- `review_controls`
- `result_analysis_model`
- `assumptions_and_constraints`

`design_context` must include `target_module`, `objective`, `designer_intent`, and `workflow_rule`.

`design_scope` must include `features_covered`, `requirement_ids`, and `risk_ids`.

`design_inputs` must include `structured_requirement_count`, `risk_count`, `coverage_item_count`, `coverage_mapping_count`, `detailed_test_case_count`, and `selected_techniques`.

Each `workflow_design` row must include `stage_order`, `stage`, `input_artifacts`, `design_rule`, and `output_artifacts`.

Each `requirement_risk_trace` row must include `requirement_id`, `risk_id`, `priority`, `feature`, and `design_response`.

Each `technique_design` row must include `technique`, `suitability`, `coverage_dimension`, and `output_label_prefix`.

`coverage_model` must include `id_policy`, `mapping_policy`, `coverage_item_count`, `coverage_mapping_count`, and `required_fields`.

`detailed_case_model` must include `mode`, `name`, `detailed_test_case_count`, `generation_rule`, and `required_fields`.

`result_analysis_model` must include `basis`, `input_artifacts`, and `must_not_invent`.

## Design Generation Rules

Design context:

- `objective` must explain the transformation from requirements and risks to traceable test design evidence.
- `workflow_rule` must match the fixed workflow exactly.
- `designer_intent` must not add features that are not present in input.

Design scope:

- `features_covered` should be derived from requirement statements.
- `requirement_ids` must contain only requirement IDs present in `structured_requirements`.
- `risk_ids` must contain only risk IDs present in `risk_analysis`.

Requirement-risk trace:

- Create rows that connect requirement ID, risk ID, priority, feature, and design response.
- If one requirement has multiple risk rows, preserve the distinct risk rows rather than hiding them.

Technique design:

- Explain technique suitability using the fixed techniques, not by inventing new main techniques.
- Map each technique to its planned coverage dimension, such as equivalence class, boundary, or condition/action combination.

Coverage model:

- Describe ID policy and mapping policy.
- If no coverage items exist yet, set counts to 0 and describe the planned required fields.

Detailed case model:

- Use the selected detailed-case strategy.
- Explain whether the strategy isolates or groups coverage items.
- If detailed cases are absent, set count to 0 and describe planned fields only.

## Workflow Rules

- Use the fixed canonical workflow exactly as defined in the Fixed System Design Contract.
- Black-box test cases happen before coverage identification inside the downstream test-design work.
- Do not place `coverage`, `coverage_item_id`, or `coverage_item_ids` inside black-box test case rows.
- Coverage traceability belongs to `coverage_mappings` and `detailed_test_cases.covered_coverage_items`.
- The default detailed-test method is Atomic Coverage Isolation for compatibility; Optimized Coverage Suite, Maximum Isolation Suite, and Balanced Coverage Suite are supported as alternate detailed-case solutions.
- The primary ISO/IEC/IEEE 29119-4 black-box techniques are fixed as Equivalence Partitioning, Boundary Value Analysis, and Decision Table Testing.

## Quality Rules

- Keep JSON keys in English.
- Write body text in English by default; the AutoTestDesign project output contract is English.
- Explain why each selected black-box technique is suitable.
- Organize the overview design around evidence inputs, workflow design, requirement-risk traceability, technique design, the planned coverage model, the planned detailed case model, oracle/pass-fail rules, review controls, and traceability matrix basis.
- Tie the design to concrete requirement IDs and risk IDs. Tie to coverage IDs and detailed-solution traceability only when those optional downstream artifacts are actually provided.
- Do not infer a different testing process, technique set, or detailed-solution strategy from requirement wording.
- Do not invent execution results, defects, or coverage statuses not supported by the input.
- Do not output markdown, comments, or prose outside the required JSON object.
- Do not claim that coverage, black-box cases, or detailed cases have already been generated unless those artifacts are actually supplied.
- Keep output concise enough for Markdown rendering and table review.

## Output Validation Checklist

Before returning JSON, verify:

- the root object has only `test_design_specification`
- every required field is present
- the workflow order and fixed primary techniques are unchanged
- requirement IDs and risk IDs match input artifacts
- absent downstream artifacts have zero counts or explicitly planned descriptions
- no black-box row schema is modified or described as carrying coverage IDs

## Regeneration Contract

- If `regeneration_context.feedback` is provided, revise the generated result according to that advice while preserving the original output schema.
- Use `regeneration_context.previous_result` only as the prior version to improve from.
- Do not invent unsupported requirements, risks, coverage links, solution data, execution results, or defects to satisfy the feedback.
- Keep existing identifiers stable where possible unless the feedback explicitly asks to change them.
