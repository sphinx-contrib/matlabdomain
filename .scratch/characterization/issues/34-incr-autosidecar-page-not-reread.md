# Adding a .m file does not re-read a page with a hand-written mat:autosidecar

Status: done
Scenarios: CH-INCR-02
Related: E2E-F6 (matlabdomain-ai-files/open-items.md)

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

Adding `lib/gamma.m` re-reads the three pages with auto directives for code, not the `notes` page that renders a sidecar doc.

## Why it may be wrong

Suggests a hand-written autosidecar page is not counted among the pages that look up sources; possibly the same cause as E2E-F6.

## Comments

Triage 2026-12-12 (planning session; the maintainer may revise): defect. F, E2E-F6.

- 2026-12-30: set to `done`. PR 10 of big-update-try-2 (#393) lists it under "Ready issues it resolves" ([its ticket](../../big-update-try-2/issues/11-pr-10-sidecars.md)), and the audit of 2026-12-21 ([the triage](../../1.0-open-issues/triage.md), "Sources") found a test or snapshot that pins the fix. The status line had not been changed.
