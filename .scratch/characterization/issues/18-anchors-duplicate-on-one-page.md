# An object described twice on one page gives no mat.duplicate

Status: ready-for-agent
Scenarios: CH-ANCHORS-08, CH-NSPACE-04, CH-CLASS-11

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

Two `mat:autofunction:: tools/scale.m` on one page, a hand-written `mat:function:: scale(x)` in `tools/`, a folder described by `mat:folder` and then `mat:autofolder`, or a member repeated by `mat:autoattribute`: the second description silently gets no anchor, and may still add an index entry that points at the first.

## Why it may be wrong

`docs/reference/warnings.rst` says `mat.duplicate` covers "an object described twice"; across pages it does warn.

## Comments

Triage 2026-12-12 (planning session; the maintainer may revise): defect. C
