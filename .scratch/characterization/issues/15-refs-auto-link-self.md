# matlab_auto_link = "all" links a function's name to itself in its own summary

Status: done
Scenarios: CH-REFS-09

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

"tool Run the tool." in `tool.m`'s help gets two links to `tool` itself.

## Why it may be wrong

A self-link adds nothing and looks odd.

## Comments

Triage 2026-12-12 (planning session; the maintainer may revise): defect. D: no self-links.

- 2026-12-30: set to `done`. PR 5 of big-update-try-2 (#387) lists it under "Ready issues it resolves" ([its ticket](../../big-update-try-2/issues/06-pr-05-help-text-and-embedded.md)), and the audit of 2026-12-21 ([the triage](../../1.0-open-issues/triage.md), "Sources") found a test or snapshot that pins the fix. The status line had not been changed.
