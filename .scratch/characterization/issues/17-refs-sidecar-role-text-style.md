# :mat:sidecar: renders its default title as inline and explicit text as literal

Status: done
Scenarios: CH-REFS-01, CH-SIDECAR-01

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

Without text the title is `<inline>`; with text it is `<literal>` (code font).

## Why it may be wrong

Minor inconsistency.

## Comments

Triage 2026-12-12 (planning session; the maintainer may revise): defect. D (minor)

- 2026-12-30: set to `done`. PR 4 of big-update-try-2 (#386) lists it under "Ready issues it resolves" ([its ticket](../../big-update-try-2/issues/05-pr-04-domain.md)), and the audit of 2026-12-21 ([the triage](../../1.0-open-issues/triage.md), "Sources") found a test or snapshot that pins the fix. The status line had not been changed.
