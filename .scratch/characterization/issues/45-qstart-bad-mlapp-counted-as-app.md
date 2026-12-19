# quickstart counts a malformed or unreadable .mlapp as an app, without a warning

Status: ready-for-agent
Scenarios: CH-QSTART-04, CH-QSTART-06

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

A `.mlapp` that is not a zip, and one without read permission, count among the apps; nothing is printed on stderr. An unreadable `.m` warns and counts as "unreadable".

## Why it may be wrong

The two file types are reported differently.

## Comments

Triage 2026-12-12 (planning session; the maintainer may revise): defect. E
