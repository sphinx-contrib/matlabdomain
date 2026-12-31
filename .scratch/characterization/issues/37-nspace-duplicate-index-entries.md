# A namespace and its only folder get the same index entry

Status: done
Scenarios: CH-NSPACE-06

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

`geo` and its only folder `+geo/` both get "geo (namespace)", with anchors `mat-+geo` and `mat-+geo/`.

## Why it may be wrong

They cannot be told apart in the general index. May be intended, since the only folder shows as "namespace geo".

## Comments

Triage 2026-12-12 (planning session; the maintainer may revise): defect. C

- 2026-12-30: set to `done`. PR 4 of big-update-try-2 (#386) lists it under "Ready issues it resolves" ([its ticket](../../big-update-try-2/issues/05-pr-04-domain.md)), and the audit of 2026-12-21 ([the triage](../../1.0-open-issues/triage.md), "Sources") found a test or snapshot that pins the fix. The status line had not been changed.
