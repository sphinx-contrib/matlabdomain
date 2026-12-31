# Another project's mat.ambiguous for a namespace lists folders that are not that namespace

Status: done
Scenarios: CH-REFS-07

A known defect of `big-update`, recorded as G4-u before the characterization suite was built (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

For a namespace name from another project's inventory, the list of objects in the `mat.ambiguous` warning takes every folder reference whose trailing `+` parts form the name (`_plus_name`): with `x/+p/`, `y/+p/` and `z/@C/+p/` it lists all three. The library's own warning and list page have only the first two, because `mat_naming.folder_namespace` applies MATLAB's rules (a `+p` inside a class folder is not the namespace `p`).

## Why it may be wrong

Local and external resolution should follow the same MATLAB rules.

## Comments

- 2026-12-30: set to `done`. PR 12 of big-update-try-2 (#395) lists it under "Ready issues it resolves" ([its ticket](../../big-update-try-2/issues/13-pr-12-external.md)), and the audit of 2026-12-21 ([the triage](../../1.0-open-issues/triage.md), "Sources") found a test or snapshot that pins the fix. The status line had not been changed.
