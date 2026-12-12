# A private file's own name links to the public file, and :any: ignores the current folder

Status: needs-triage
Scenarios: CH-ANCHORS-06
Related: E2E-F1 (matlabdomain-ai-files/open-items.md)

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

In `c/private/g.m`'s help, `g` links to `c/g.m`, not to itself. After `mat:currentfolder:: c/`, `:any:`g`` links `c/g.m` while `:mat:func:`g`` stays text.

## Why it may be wrong

MATLAB calls the private file from inside `c/private/`; `:any:` and the typed role disagree.

## Comments
