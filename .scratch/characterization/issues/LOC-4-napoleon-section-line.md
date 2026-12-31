# A warning inside a napoleon Args:/Returns: section names the section's first line

Status: done
Scenarios: CH-HELP-09

A known defect of `big-update`, recorded as LOC-4 before the characterization suite was built (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

With `sphinx.ext.napoleon`, a problem on a line of a rewritten `Args:` or `Returns:` block of help text is reported at the block's first line (`napo.m:4` for line 6). A fix: align by text inside size-changing blocks in `follow_lines`. See also CHF-29 for a case with no line at all.

## Why it may be wrong

A warning must name the line it is about.

## Comments

- 2026-12-30: set to `done`. PR 5 of big-update-try-2 (#387) lists it under "Ready issues it resolves" ([its ticket](../../big-update-try-2/issues/06-pr-05-help-text-and-embedded.md)), and the audit of 2026-12-21 ([the triage](../../1.0-open-issues/triage.md), "Sources") found a test or snapshot that pins the fix. The status line had not been changed.
