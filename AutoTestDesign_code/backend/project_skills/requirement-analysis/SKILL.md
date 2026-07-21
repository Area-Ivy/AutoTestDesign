---
name: requirement-analysis
description: Parse imported software requirements into structured test-design ingredients. Use when AutoTestDesign ingests CSV, plain text, copied tables, or manual requirements and must identify fields, ranges, conditions, expected actions, states, transitions, risks, and initial coverage candidates.
---

# Requirement Analysis

## Goal

Turn raw requirement text into reliable testing ingredients for downstream AI-assisted test design.

This skill supports:

- FR 1.0 input/parsing
- FR 1.1 requirement structuring
- FR 2.0 risk analysis
- early coverage item identification
- designer review before final test generation

## Workflow

1. Normalize input into individual requirement records.
2. Preserve explicit IDs; generate stable IDs only when missing.
3. Clean copied tables, CSV text, Markdown rows, bullets, duplicate IDs, and mixed Chinese/English headers.
4. Extract testable facts:
   - input fields
   - data ranges and boundaries
   - conditions and predicates
   - expected actions
   - states and transitions
5. Assign risk score and priority from testing risk, not from wording alone.
6. Emit coverage candidates for later designer review.

## Extraction Rules

Extract only facts that are stated or strongly implied.

Use empty lists for missing facts.

Do not invent:

- data ranges
- roles
- account statuses
- security behavior
- state transitions
- expected messages

If a requirement is ambiguous, keep the row and record uncertainty for review.

## Risk Rules

Score from 0 to 100 using:

- impact
- likelihood
- security impact
- complexity
- usage frequency

Priority:

- `High`: 75-100
- `Medium`: 45-74
- `Low`: 0-44

## Output Expectations

The result must be suitable for editable tables and later export.

Every downstream artifact must be traceable back to requirement ID.

Do not generate final tests until coverage items and strategies have had a designer review opportunity.
