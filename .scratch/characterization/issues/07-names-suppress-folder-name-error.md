# suppress_warnings hides the mat.folder_name error, which exits 0 without a location

Status: done
Scenarios: CH-NAMES-09, CH-NAMES-12

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

A folder named like a supported file (`x.m/`, `y.rst/`, `notes.MD/`) gives `ERROR: ... [mat.folder_name]` with no file location, and the build exits 0. With `suppress_warnings = ["mat.folder_name"]` the errors disappear.

## Why it may be wrong

`docs/reference/warnings.rst` says `suppress_warnings` does not hide it.

## Comments

Triage 2026-12-12 (planning session; the maintainer may revise): defect. A, and the docs say `suppress_warnings` cannot hide it.

- 2026-12-30: set to `done`. PR 1 of big-update-try-2 (#381) lists it under "Ready issues it resolves" ([its ticket](../../big-update-try-2/issues/02-pr-01-foundation.md)), and the audit of 2026-12-21 ([the triage](../../1.0-open-issues/triage.md), "Sources") found a test or snapshot that pins the fix. The status line had not been changed.
