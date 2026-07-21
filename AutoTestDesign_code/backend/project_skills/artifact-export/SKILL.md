---
name: artifact-export
description: Export AutoTestDesign outputs into structured artifacts for test management import and assignment evidence. Use when AutoTestDesign needs FR 6.0 JSON, CSV, Excel, traceability packages, risk scores, optimized suites, review logs, skill catalog, prompt design, or result-analysis evidence.
---

# Artifact Export

## Goal

Package all generated and designer-reviewed test design artifacts in a form suitable for:

- test management tool import
- assignment grading
- traceability inspection
- presentation evidence
- rerunning or auditing the design process

## Required Artifact Groups

Export these groups when available:

- imported requirements
- test plan
- overview design
- integrated Markdown document
- structured requirements
- risk scores
- coverage items
- selected strategies
- black-box test cases
- state-model or white-box test artifacts
- test oracles
- coverage analysis and traceability matrix
- optimized test suite
- human review log
- prompt design notes
- improvement evidence
- skill catalog

## Format Rules

Use stable, readable column names.

Prefer these formats:

- JSON package for complete evidence
- Markdown for the integrated test documentation
- CSV for test cases, optimized suite, coverage items, and traceability matrix
- Excel workbook with separate sheets for major artifact groups

## Traceability Rules

Every exported downstream artifact should preserve:

- document keys such as `test_plan`, `test_design_specification`, and `integrated_ieee829_document`
- `requirement_id`
- coverage item IDs where applicable
- test method or technique
- priority or risk
- expected result or oracle basis where applicable

Do not remove designer review evidence from final export.

## Quality Gates

- Exported files must be machine-readable.
- Sheet and column names must stay stable across runs.
- Missing optional artifacts may be represented as empty sheets or empty arrays.
- The export must make the assignment workflow auditable from concept through improvement evidence.
