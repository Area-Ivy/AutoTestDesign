---
name: technique-assignment
description: Select the best test strategy for every coverage item and output the coverage item strategy selection table.
---

# Technique Assignment

## Goal

For each coverage item, select the most appropriate test strategy and coverage criterion.

## Input

The input is the reviewed `coverage_items` table.

## Dependency Contract

Required input:

- `coverage_items`

Optional context:

- risk rows referenced by the coverage items
- requirement rows referenced by the coverage items

Do not require black-box case bodies, detailed cases, execution results, or source-code evidence for this strategy selection stage.

## Strategy Selection Rules

- Use `Equivalence Partitioning` for valid/invalid classes and user/input categories.
- Use `Boundary Value Analysis` for ranges, counts, limits, and edge values.
- Use `Decision Table Testing` for multi-condition business rules.
- Use `State Transition Testing` for behavior that changes by state.
- Use `Security Testing` for unsafe rendering, injection, ownership, or authorization risks.
- Use `Negative Testing` for missing targets, invalid values, bad methods, and rejected actions.

Choose one best `selected_method`. The `criterion` may be the same method or a more specific coverage criterion.

## Conflict Resolution Rules

When a coverage item matches multiple methods, choose the most specific method using this order:

1. `Security Testing` for unsafe rendering, injection, ownership, or authorization exposure.
2. `Decision Table Testing` for multi-condition rule combinations.
3. `Boundary Value Analysis` for explicit limits, counts, lengths, or edge values.
4. `State Transition Testing` for state-dependent behavior.
5. `Negative Testing` for rejected invalid inputs or missing targets that are not better explained by security or decision rules.
6. `Equivalence Partitioning` for broad valid/invalid classes.

If the original coverage label is `EP`, `BV`, or `DT`, respect that label unless the coverage point clearly indicates a stronger risk-specific method such as security.

## Target Coverage Level Rules

Write `target_coverage_level` as a concrete coverage goal:

- EP: cover at least one valid and one invalid class for the relevant input or state class.
- BVA: cover min, max, just-below, and just-above where limits are known.
- DT: cover all material condition/action combinations, prioritizing high-risk combinations.
- State Transition: cover all states or transitions named by the selected criterion.
- Security: cover allowed and denied roles, ownership states, or unsafe content outcomes.
- Negative Testing: cover missing, malformed, unauthorized, or invalid variants.

## Output Contract

Return JSON only. The root object must contain only `coverage_strategies`.

Each row must contain exactly:

- `coverage_id`
- `requirement`
- `risk`
- `coverage_point`
- `selected_method`
- `criterion`
- `target_coverage_level`

## Output JSON Shape

```json
{
  "coverage_strategies": [
    {
      "coverage_id": "CI-001",
      "requirement": "QA-FR-01",
      "risk": "QA-R-001",
      "coverage_point": "Authentication required for Q&A list/detail/create/vote pages",
      "selected_method": "Decision Table Testing",
      "criterion": "Decision Table Testing",
      "target_coverage_level": "Cover all material condition/action combinations"
    }
  ]
}
```

## Quality Rules

- Every input coverage item must have exactly one strategy row.
- Preserve IDs exactly.
- Do not output black-box test cases.
- Do not invent new coverage IDs.
- Do not output more than one row for the same coverage item.
- Keep selected methods consistent with the observable coverage point and risk.

## Output Validation Checklist

Before returning JSON, verify:

- the root object has only `coverage_strategies`
- every input coverage ID has exactly one strategy row
- no output row references a missing coverage ID
- every row has exactly the required fields
- `target_coverage_level` is concrete enough for later test design

## Regeneration Contract

- If `regeneration_context.feedback` is provided, revise the generated result according to that advice while preserving the original output schema.
- Use `regeneration_context.previous_result` only as the prior version to improve from.
- Do not invent unsupported coverage items, IDs, or strategy evidence to satisfy the feedback.
- Keep existing IDs stable where possible unless the feedback explicitly asks to split, merge, remove, or add items.
