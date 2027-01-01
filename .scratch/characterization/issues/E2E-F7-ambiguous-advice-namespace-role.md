# mat.ambiguous advises :mat:namespace: when that role was written

Status: done
Scenarios: CH-REFS-04

A known defect of `big-update`, recorded as E2E-F7 before the characterization suite was built (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

For a local `:mat:namespace:` role to a namespace of several folders that is not documented as a namespace, the warning still advises "... or mat:namespace, mat:autonamespace or :mat:namespace: for the whole namespace".

## Why it may be wrong

The advice names the role the user already wrote.

## Comments

- 2026-12-30: set to `done`. PR 4 of big-update-try-2 (#386) lists it under "Ready issues it resolves" ([its ticket](../../big-update-try-2/issues/05-pr-04-domain.md)), and the audit of 2026-12-21 ([the triage](../../1.0-open-issues/triage.md), "Sources") found a test or snapshot that pins the fix. The status line had not been changed.
