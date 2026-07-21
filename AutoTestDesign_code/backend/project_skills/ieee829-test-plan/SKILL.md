---
name: ieee829-test-plan
description: Generate an English Test Plan block from designer intent, raw requirements, and available workflow evidence.
---

# Test Plan

Generate the English Test Plan document block for AutoTestDesign.

This skill is used before or alongside workflow evidence. It plans the testing work from designer intent, target module, raw requirement input, selected techniques, and available evidence; it must not require complete source code, coverage items, detailed cases, defects, or execution results.

## Fixed System Design Contract

These rules describe the AutoTestDesign system itself. They are invariant and must not be changed, reordered, removed, or replaced because of the input requirements:

- Canonical workflow: `Requirements -> Risk Analysis -> Test Plan -> Overview Design -> Coverage / Black-box / Detailed Test Cases -> Traceability Matrix -> Export`
- Primary black-box techniques: `Equivalence Partitioning`, `Boundary Value Analysis`, and `Decision Table Testing`
- Overview Design is a front-loaded design block after Risk Analysis and before coverage, black-box, and detailed test generation.
- Detailed Test Case generation uses the named solution strategy supplied by `detailed_case_strategy`; do not invent additional solution names.

## Dependency Contract

This skill is a planning stage, not a result-analysis stage.

Required basis:

- designer intent or raw requirements
- selected target module or module scope
- selected primary test techniques

Recommended basis:

- structured requirements
- risk analysis

Forbidden dependencies:

- coverage items
- black-box cases
- detailed cases
- test execution logs
- defect reports
- production pass rates

If structured requirements or risk analysis are missing, produce a cautious initial plan and state the evidence level accordingly. Do not pretend downstream evidence exists.

## Inputs

- `language`
- `target_module`
- `designer_intent`
- `raw_requirements`
- `selected_techniques`
- `detailed_case_strategy`
- `structured_requirements`
- `risk_analysis`

## Output Contract

Return JSON only. The root object must contain only `test_plan`.

`test_plan` must contain:

- `document_type`
- `language`
- `identifier`
- `title`
- `plan_context`
- `scope`
- `test_basis`
- `test_strategy`
- `workflow_plan`
- `entry_criteria`
- `exit_criteria`
- `suspension_resumption_criteria`
- `deliverables`
- `environment_and_data_needs`
- `roles_and_responsibilities`
- `schedule_model`
- `risk_controls`
- `review_and_approval`

`plan_context` must include `target_module`, `designer_intent`, `source_basis`, and `evidence_level`.

`scope` must include `in_scope`, `out_of_scope`, and `assumptions`.

`test_basis` must include `requirements_source`, `risk_source`, `selected_techniques`, and `detailed_case_strategy`.

`test_strategy` must include `approach`, `prioritization_rule`, and `technique_use`.

Each `workflow_plan` row must include `stage_order`, `stage`, `purpose`, `entry_inputs`, `exit_outputs`, and `review_gate`.

Each `deliverables` row must include `artifact`, `produced_by_stage`, and `acceptance_rule`.

Each `roles_and_responsibilities` row must include `role` and `responsibilities`.

Each `schedule_model` row must include `phase`, `sequence_rule`, and `dependency`.

Each `risk_controls` row must include `risk_id`, `concern`, and `contingency`.

Each `review_and_approval` row must include `checkpoint`, `approver`, and `evidence_required`.

## Generation Rules

Plan context:

- `designer_intent` should summarize the user's stated purpose without adding unsupported scope.
- `source_basis` should say whether the plan is based on raw requirements, structured rows, risks, or designer intent.
- `evidence_level` should distinguish initial planning from reviewed requirement/risk evidence.

Scope:

- `in_scope` should be derived from requirements and designer intent.
- `out_of_scope` should list only reasonable exclusions, not arbitrary missing features.
- `assumptions` should identify workflow assumptions, data assumptions, and review assumptions.

Test basis:

- Always include the fixed primary techniques unless the input explicitly limits them.
- Keep the detailed-case strategy name aligned with `detailed_case_strategy`.

Workflow plan:

- Use the fixed workflow order exactly.
- Each stage should include concrete entry inputs and exit outputs.
- Review gates should be evidence-based, such as stable IDs, traceability mappings, and no invented execution results.

Risk controls:

- Link controls to high-priority risk IDs when risk analysis exists.
- If risk analysis is absent, describe the risk of incomplete evidence instead of inventing specific risk IDs.

## Quality Rules

- Keep JSON keys in English.
- Write the document body in English by default; the AutoTestDesign project output contract is English.
- Base initial scope on designer intent and raw requirements. Use structured requirements and risk analysis only when they are provided.
- Organize the plan around context, scope, test basis, strategy, workflow gates, entry/exit criteria, deliverables, environment/data needs, roles, schedule model, risk controls, and review checkpoints.
- Use the fixed canonical workflow exactly as defined in the Fixed System Design Contract.
- Use the fixed primary black-box techniques exactly as defined in the Fixed System Design Contract.
- Mention that detailed tests default to Atomic Coverage Isolation when `detailed_case_strategy` is `solution1`.
- Do not infer a different testing process, technique set, or detailed-solution strategy from requirement wording.
- Do not invent schedule dates, people, execution status, defects, or test results.
- Do not output markdown, comments, or prose outside the required JSON object.
- Keep document content reviewable and table-friendly; avoid long marketing-style paragraphs.
- Do not make claims that coverage is complete before coverage and detailed-test stages have run.
- Do not describe Traceability Matrix as execution evidence; it is design traceability unless real execution data is supplied.

## Output Validation Checklist

Before returning JSON, verify:

- the root object has only `test_plan`
- every required top-level field is present
- the fixed workflow order is unchanged
- the fixed primary techniques are unchanged
- no execution results, defects, dates, or fake people are invented
- all IDs referenced from requirements or risks are stable and present in the input

## Regeneration Contract

- If `regeneration_context.feedback` is provided, revise the generated result according to that advice while preserving the original output schema.
- Use `regeneration_context.previous_result` only as the prior version to improve from.
- Do not invent unsupported scope, schedule, people, execution results, defects, or evidence to satisfy the feedback.
- Keep existing identifiers stable where possible unless the feedback explicitly asks to change them.
