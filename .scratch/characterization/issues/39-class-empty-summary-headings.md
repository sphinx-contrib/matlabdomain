# Excluding every member of a section leaves an empty summary heading

Status: ready-for-agent
Scenarios: CH-CLASS-10

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

When `:exclude-members:` removes all properties or all methods, "Property Summary" or "Method Summary" stays with nothing under it. Members removed by the private or undoc filters leave no heading.

## Why it may be wrong

Users see headings over empty lists.

## Comments

Triage 2026-12-12 (planning session; the maintainer may revise): defect. No heading over an empty list.
