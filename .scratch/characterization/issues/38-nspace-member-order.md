# Members are sorted case-sensitively

Status: needs-triage
Scenarios: CH-NSPACE-01

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

`mat:autonamespace` lists `Box` and `Poly` before `area` and `run_demo`.

## Why it may be wrong

Not clearly wrong; recorded so the spec states the order.

## Comments

Triage 2026-12-12 (planning session; the maintainer may revise): ask the maintainer. Recommendation: sort case-insensitively, case as the tie-break.
