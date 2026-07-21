---
name: target-harness
description: Run an end-to-end evidence harness for the selected target application. Use when AutoTestDesign needs to demonstrate practical usefulness by generating Bootcamp Q&A artifacts, validating FR coverage, executing pytest evidence checks, and producing machine-readable and human-readable harness reports.
---

# Target Harness

## Workflow

1. Load the target requirements CSV.
2. Build AutoTestDesign artifacts with a representative designer review log entry.
3. Export JSON, CSV, and Excel artifacts.
4. Validate assignment FR coverage and skill usage.
5. Run pytest evidence checks for the tool pipeline and target-application artifact flow.
6. Produce `harness_report.json` and `harness_report.md`.

## Output Contract

The harness report must include generated artifact counts, skill coverage, technique coverage, FR checks, pytest command/result, and evidence file paths.
