# A role to an excluded file warns like a role to a typo

Status: ready-for-agent
Scenarios: CH-CONFIG-09

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

A role to a file left out by `matlab_src_exclude_patterns` (or not matched by the include patterns) gives the plain `ref.func` "not found" warning.

## Why it may be wrong

Minor: no hint that the file exists but was excluded.

## Comments

Triage 2026-12-12 (planning session; the maintainer may revise): defect. B (minor): say that the file exists but is excluded.
