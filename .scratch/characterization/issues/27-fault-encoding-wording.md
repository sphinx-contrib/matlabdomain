# Encoding warnings spell UTF-8 two ways

Status: done
Scenarios: CH-FAULT-04

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

The BOM-plus-invalid-byte case says "not valid utf-8"; the fallback case says "UTF-8".

## Why it may be wrong

Minor wording.

## Comments

Triage 2026-12-12 (planning session; the maintainer may revise): defect. Minor wording.

- 2026-12-30: set to `done`. PR 1 of big-update-try-2 (#381) lists it under "Ready issues it resolves" ([its ticket](../../big-update-try-2/issues/02-pr-01-foundation.md)), and the audit of 2026-12-21 ([the triage](../../1.0-open-issues/triage.md), "Sources") found a test or snapshot that pins the fix. The status line had not been changed.
