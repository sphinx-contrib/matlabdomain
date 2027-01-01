# With napoleon, a problem in a Returns: section has no line at all

Status: done
Scenarios: CH-HELP-09
Related: LOC-4 (matlabdomain-ai-files/open-items.md)

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

An unknown target in `Returns:` is reported as `docstring of napo.m::` (empty line number). Without napoleon the same target is at line 9.

## Why it may be wrong

Worse than LOC-4's "block's first line".

## Comments

Triage 2026-12-12 (planning session; the maintainer may revise): defect. A, LOC-4.

- 2026-12-30: set to `done`. PR 5 of big-update-try-2 (#387) lists it under "Ready issues it resolves" ([its ticket](../../big-update-try-2/issues/06-pr-05-help-text-and-embedded.md)), and the audit of 2026-12-21 ([the triage](../../1.0-open-issues/triage.md), "Sources") found a test or snapshot that pins the fix. The status line had not been changed.
