# Several warnings name no file or line

Status: done
Scenarios: CH-CLASSIFY-01, CH-CLASSIFY-04, CH-FAULT-02, CH-FAULT-03, CH-FTYPE-05, CH-APICHECK-04, CH-NAMES-09

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

`mat.invalid_matlab` for "first line of code makes it a …, but tree-sitter parsed a script", `mat.empty_code_file`, `mat.parse_error` for an invalid `.mlapp` and `mat.folder_name` are printed without a location. The `.mlapp` ones also show Python exception names (`BadZipFile`, a `KeyError` repr), and the first one names the parser.

## Why it may be wrong

Other warnings of the same files have `file:line`; users find these only from the reference inside the message.

## Comments

Triage 2026-12-12 (planning session; the maintainer may revise): defect. A

- 2026-12-30: set to `done`. PR 1 of big-update-try-2 (#381) lists it under "Ready issues it resolves" ([its ticket](../../big-update-try-2/issues/02-pr-01-foundation.md)), and the audit of 2026-12-21 ([the triage](../../1.0-open-issues/triage.md), "Sources") found a test or snapshot that pins the fix. The status line had not been changed.
