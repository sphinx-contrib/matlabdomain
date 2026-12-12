# A method file takes the help block before its function line

Status: needs-info
Scenarios: CH-HELP-04

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

`@Dial/turn.m` uses the block before `function` (the file-function rule), not the method rule (only the block after).

## Why it may be wrong

May be correct; to check in MATLAB, with the release named.

## Comments

Triage 2026-12-12 (planning session; the maintainer may revise): check in MATLAB. What `help Dial.turn` shows for a block before `function` in a method file; check in R2025b.
