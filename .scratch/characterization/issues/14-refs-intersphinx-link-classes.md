# Intersphinx links without their own text lose the xref classes

Status: done
Scenarios: CH-REFS-06

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

A link into another project without explicit text is a bare `<literal>`; local links, links with text and folder links keep `xref mat mat-<role>`.

## Why it may be wrong

Styling differs between local and external links of the same role.

## Comments

Triage 2026-12-12 (planning session; the maintainer may revise): defect. D (minor)

- 2026-12-30: set to `done`. PR 12 of big-update-try-2 (#395) lists it under "Ready issues it resolves" ([its ticket](../../big-update-try-2/issues/13-pr-12-external.md)), and the audit of 2026-12-21 ([the triage](../../1.0-open-issues/triage.md), "Sources") found a test or snapshot that pins the fix. The status line had not been changed.
