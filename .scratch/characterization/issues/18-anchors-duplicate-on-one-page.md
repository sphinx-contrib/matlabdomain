# An object described twice on one page gives no mat.duplicate

Status: done
Scenarios: CH-ANCHORS-08, CH-NSPACE-04, CH-CLASS-11

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

Two `mat:autofunction:: tools/scale.m` on one page, a hand-written `mat:function:: scale(x)` in `tools/`, a folder described by `mat:folder` and then `mat:autofolder`, or a member repeated by `mat:autoattribute`: the second description silently gets no anchor, and may still add an index entry that points at the first.

## Why it may be wrong

`docs/reference/warnings.rst` says `mat.duplicate` covers "an object described twice"; across pages it does warn.

## Comments

Triage 2026-12-12 (planning session; the maintainer may revise): defect. C

- 2026-12-30: set to `done`. PR 3 of big-update-try-2 (#385) lists it under "Ready issues it resolves" ([its ticket](../../big-update-try-2/issues/04-pr-03-page-records.md)), and the audit of 2026-12-21 ([the triage](../../1.0-open-issues/triage.md), "Sources") found a test or snapshot that pins the fix. The status line had not been changed.
