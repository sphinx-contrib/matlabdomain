# The :members: warning of a folder mentions `__all__`

Status: done
Scenarios: CH-NSPACE-05

A known defect of `big-update`, recorded as E2E-F3 before the characterization suite was built (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

A name in a folder's `:members:` that is not a member gives "missing attribute mentioned in :members: or `__all__`: folder tools, attribute X". The namespace version says "in :members:" only.

## Why it may be wrong

MATLAB folders have no `__all__`; the wording is Python autodoc's.

## Comments

- 2026-12-30: set to `done`. PR 9 of big-update-try-2 (#391) lists it under "Ready issues it resolves" ([its ticket](../../big-update-try-2/issues/10-pr-09-folder-documenters.md)), and the audit of 2026-12-21 ([the triage](../../1.0-open-issues/triage.md), "Sources") found a test or snapshot that pins the fix. The status line had not been changed.
