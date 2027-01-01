# An included file in help text resolves images and nested includes from the page

Status: done
Scenarios: CH-HELP-10

A known defect of `big-update`, recorded as E2E-F4 before the characterization suite was built (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

When help text includes a file (`.. include::`), images and nested includes inside that file resolve from the page that renders the help, not from the included file's folder as they do in sidecar docs. Aligning them moves image targets, so it changes links.

## Why it may be wrong

Paths in a file should mean the same wherever the file is rendered.

## Comments

- 2026-12-30: set to `done`. PR 5 of big-update-try-2 (#387) lists it under "Ready issues it resolves" ([its ticket](../../big-update-try-2/issues/06-pr-05-help-text-and-embedded.md)), and the audit of 2026-12-21 ([the triage](../../1.0-open-issues/triage.md), "Sources") found a test or snapshot that pins the fix. The status line had not been changed.
