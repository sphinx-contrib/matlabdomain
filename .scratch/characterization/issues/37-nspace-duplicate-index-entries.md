# A namespace and its only folder get the same index entry

Status: ready-for-agent
Scenarios: CH-NSPACE-06

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

`geo` and its only folder `+geo/` both get "geo (namespace)", with anchors `mat-+geo` and `mat-+geo/`.

## Why it may be wrong

They cannot be told apart in the general index. May be intended, since the only folder shows as "namespace geo".

## Comments

Triage 2026-12-12 (planning session; the maintainer may revise): defect. C
