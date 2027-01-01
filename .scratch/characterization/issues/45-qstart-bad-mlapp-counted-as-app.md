# quickstart counts a malformed or unreadable .mlapp as an app, without a warning

Status: done
Scenarios: CH-QSTART-04, CH-QSTART-06

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

A `.mlapp` that is not a zip, and one without read permission, count among the apps; nothing is printed on stderr. An unreadable `.m` warns and counts as "unreadable".

## Why it may be wrong

The two file types are reported differently.

## Comments

Triage 2026-12-12 (planning session; the maintainer may revise): defect. E

- 2026-12-30: set to `done`. PR 11 of big-update-try-2 (#394) lists it under "Ready issues it resolves" ([its ticket](../../big-update-try-2/issues/12-pr-11-mlapp.md)), and the audit of 2026-12-21 ([the triage](../../1.0-open-issues/triage.md), "Sources") found a test or snapshot that pins the fix. The status line had not been changed.
