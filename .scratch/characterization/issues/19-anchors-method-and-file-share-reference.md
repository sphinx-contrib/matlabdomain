# A method and a file can share one path reference

Status: needs-triage
Scenarios: CH-ANCHORS-08

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

The method `m` of class `Odd.m` and the file `Odd.m.m` both have the path reference `Odd.m.m`. `mat:autofunction:: Odd.m.m` renders the method, so the file is never documented; only `mat.not_callable` is reported for it.

## Why it may be wrong

`docs/user-guide/referencing.rst` says distinct references never share an anchor.

## Comments

Triage 2026-12-12 (planning session; the maintainer may revise): ask the maintainer. Breaks "distinct references never share an anchor". Recommendation: keep the public reference format, detect the collision and warn; `Odd.m.m` is not a name MATLAB can call.
