# A NUL byte in help text acts as a reST escape

Status: ready-for-agent
Scenarios: CH-FAULT-05

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

`help\0 here.` is shown as "helphere.": the NUL and the space after it go.

## Why it may be wrong

Probably docutils' internal escape marker; the help text is not cleaned before parsing.

## Comments

Triage 2026-12-12 (planning session; the maintainer may revise): defect. Control characters are cleaned from help text before parsing.
