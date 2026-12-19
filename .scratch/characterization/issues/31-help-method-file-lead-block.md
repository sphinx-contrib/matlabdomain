# A method file takes the help block before its function line

Status: wontfix
Scenarios: CH-HELP-04

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

`@Dial/turn.m` uses the block before `function` (the file-function rule), not the method rule (only the block after).

## Why it may be wrong

May be correct; to check in MATLAB, with the release named.

## Comments

Triage 2026-12-12 (planning session; the maintainer may revise): check in MATLAB. What `help Dial.turn` shows for a block before `function` in a method file; check in R2025b.

Checked 2026-12-13 in MATLAB R2026b Update 1 (R2025b is not installed; the status is left for the maintainer): for `@Dial/turn.m` with a block before `function` and one after, `help Dial.turn` shows the block before. A method file with only a block after shows that one. So the pinned behaviour is MATLAB's.

2026-12-13, the maintainer: not a defect. MATLAB R2026b does the same, so the pinned behaviour stays and CH-HELP-04 does not change.
