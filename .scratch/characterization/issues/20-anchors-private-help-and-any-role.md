# A private file's own name links to the public file, and :any: ignores the current folder

Status: done
Scenarios: CH-ANCHORS-06
Related: E2E-F1 (matlabdomain-ai-files/open-items.md)

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

In `c/private/g.m`'s help, `g` links to `c/g.m`, not to itself. After `mat:currentfolder:: c/`, `:any:`g`` links `c/g.m` while `:mat:func:`g`` stays text.

## Why it may be wrong

MATLAB calls the private file from inside `c/private/`; `:any:` and the typed role disagree.

## Comments

Triage 2026-12-12 (planning session; the maintainer may revise): defect. D: inside `c/private/g.m`, MATLAB resolves `g` to the private `g`.

- 2026-12-30: set to `done`. PR 4 of big-update-try-2 (#386) lists it under "Ready issues it resolves" ([its ticket](../../big-update-try-2/issues/05-pr-04-domain.md)), and the audit of 2026-12-21 ([the triage](../../1.0-open-issues/triage.md), "Sources") found a test or snapshot that pins the fix. The status line had not been changed.
