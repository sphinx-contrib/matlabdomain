# mat.ambiguous advises mat:namespace when the namespace is already documented

Status: done
Scenarios: CH-REFS-04
Related: E2E-F7 (matlabdomain-ai-files/open-items.md)

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

With `.. mat:namespace:: p` on the page, `:mat:folder:`p`` still advises "... mat:namespace ... for the whole namespace".

## Why it may be wrong

The advice is already followed; the same wording problem as E2E-F7.

## Comments

Triage 2026-12-12 (planning session; the maintainer may revise): defect. B, with E2E-F7.

- 2026-12-30: set to `done`. PR 4 of big-update-try-2 (#386) lists it under "Ready issues it resolves" ([its ticket](../../big-update-try-2/issues/05-pr-04-domain.md)), and the audit of 2026-12-21 ([the triage](../../1.0-open-issues/triage.md), "Sources") found a test or snapshot that pins the fix. The status line had not been changed.
