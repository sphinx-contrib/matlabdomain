# With napoleon, a problem in a Returns: section has no line at all

Status: ready-for-agent
Scenarios: CH-HELP-09
Related: LOC-4 (matlabdomain-ai-files/open-items.md)

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

An unknown target in `Returns:` is reported as `docstring of napo.m::` (empty line number). Without napoleon the same target is at line 9.

## Why it may be wrong

Worse than LOC-4's "block's first line".

## Comments

Triage 2026-12-12 (planning session; the maintainer may revise): defect. A, LOC-4.
