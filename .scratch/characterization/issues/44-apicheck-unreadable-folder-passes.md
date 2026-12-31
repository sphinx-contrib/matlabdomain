# An unreadable folder drops out of the api-check summary and the check passes

Status: done
Scenarios: CH-APICHECK-06

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

The files of a folder with mode 000 are not counted anywhere; the build exits 0 with only a `mat.parse_error` warning. An unreadable file is counted as "1 unreadable".

## Why it may be wrong

A CI run could miss a whole folder.

## Comments

Triage 2026-12-12 (planning session; the maintainer may revise): defect. CI could miss a whole folder: count it as unreadable and fail like an unreadable file.

- 2026-12-30: set to `done`. PR 15 of big-update-try-2 (#398) lists it under "Ready issues it resolves" ([its ticket](../../big-update-try-2/issues/16-pr-15-api-check-rules.md)), and the audit of 2026-12-21 ([the triage](../../1.0-open-issues/triage.md), "Sources") found a test or snapshot that pins the fix. The status line had not been changed.
