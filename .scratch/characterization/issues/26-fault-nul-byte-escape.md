# A NUL byte in help text acts as a reST escape

Status: done
Scenarios: CH-FAULT-05

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

`help\0 here.` is shown as "helphere.": the NUL and the space after it go.

## Why it may be wrong

Probably docutils' internal escape marker; the help text is not cleaned before parsing.

## Comments

Triage 2026-12-12 (planning session; the maintainer may revise): defect. Control characters are cleaned from help text before parsing.

- 2026-12-30: set to `done`. PR 5 of big-update-try-2 (#387) lists it under "Ready issues it resolves" ([its ticket](../../big-update-try-2/issues/06-pr-05-help-text-and-embedded.md)), and the audit of 2026-12-21 ([the triage](../../1.0-open-issues/triage.md), "Sources") found a test or snapshot that pins the fix. The status line had not been changed.
