# api-check findings suggest built-in headings after section labels replaced them

Status: ready-for-agent
Scenarios: CH-APICHECK-03

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

With `matlab_api_check_section_labels = {"example": ["Beispiel"]}`, a finding still says "(such as \"Example:\")", which no longer passes; with `"name-value": []` it suggests "Name-Value Arguments:", which nothing accepts.

## Why it may be wrong

The advice is wrong for the configured labels.

## Comments

Triage 2026-12-12 (planning session; the maintainer may revise): defect. B
