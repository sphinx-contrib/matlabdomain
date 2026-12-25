# A method and a file can share one path reference

Status: done
Scenarios: CH-ANCHORS-08

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

The method `m` of class `Odd.m` and the file `Odd.m.m` both have the path reference `Odd.m.m`. `mat:autofunction:: Odd.m.m` renders the method, so the file is never documented; only `mat.not_callable` is reported for it.

## Why it may be wrong

`docs/user-guide/referencing.rst` says distinct references never share an anchor.

## Comments

Triage 2026-12-12 (planning session; the maintainer may revise): ask the maintainer. Breaks "distinct references never share an anchor". Recommendation: keep the public reference format, detect the collision and warn; `Odd.m.m` is not a name MATLAB can call.

2026-12-24, PR 27: done, as an accepted cost, by [the lookup rules](../../1.0-open-issues/lookup-rules.md). A path ends after its first extension that the end of the text, `(`, white space or a member follows, so `/Odd.m.m` always reads as the member `m` of `/Odd.m`. The file of that name has no text a page could write, and MATLAB cannot call it. Two objects no longer share an anchor by accident: a sidecar doc has the anchor `mat-sidecar-` and its path, since `/Cls.m.md` is also a member.
