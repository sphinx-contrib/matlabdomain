# Warnings in and after .. include:: in an .rst sidecar doc are reported at the wrong place

Status: done
Scenarios: CH-SIDECAR-03

A known defect of `big-update`, recorded as LOC-1 before the characterization suite was built (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

In an `.rst` sidecar doc with `.. include::`, a warning from the included file and one from a line after the include are reported at later lines of the sidecar doc (`guide.rst:11` for `inc.rst:3`). Cause found: `_reporting_at` uses `lambda line: (path, line)`; a fix is `switch_source_input` in `parse_file`.

## Why it may be wrong

A warning must name the file and line it is about.

## Comments

- 2026-12-30: set to `done`. PR 10 of big-update-try-2 (#393) lists it under "Ready issues it resolves" ([its ticket](../../big-update-try-2/issues/11-pr-10-sidecars.md)), and the audit of 2026-12-21 ([the triage](../../1.0-open-issues/triage.md), "Sources") found a test or snapshot that pins the fix. The status line had not been changed.
