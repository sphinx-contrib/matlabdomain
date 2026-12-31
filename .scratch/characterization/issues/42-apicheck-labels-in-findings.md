# api-check findings suggest built-in headings after section labels replaced them

Status: done
Scenarios: CH-APICHECK-03

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

With `matlab_api_check_section_labels = {"example": ["Beispiel"]}`, a finding still says "(such as \"Example:\")", which no longer passes; with `"name-value": []` it suggests "Name-Value Arguments:", which nothing accepts.

## Why it may be wrong

The advice is wrong for the configured labels.

## Comments

Triage 2026-12-12 (planning session; the maintainer may revise): defect. B

- 2026-12-30: set to `done`. PR 15 of big-update-try-2 (#398) lists it under "Ready issues it resolves" ([its ticket](../../big-update-try-2/issues/16-pr-15-api-check-rules.md)), and the audit of 2026-12-21 ([the triage](../../1.0-open-issues/triage.md), "Sources") found a test or snapshot that pins the fix. The status line had not been changed.
