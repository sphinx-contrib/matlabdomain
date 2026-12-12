# A method file takes the help block before its function line

Status: needs-triage
Scenarios: CH-HELP-04

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

`@Dial/turn.m` uses the block before `function` (the file-function rule), not the method rule (only the block after).

## Why it may be wrong

May be correct; to check in MATLAB, with the release named.

## Comments
