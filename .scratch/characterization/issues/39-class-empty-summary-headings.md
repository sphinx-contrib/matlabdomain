# Excluding every member of a section leaves an empty summary heading

Status: needs-triage
Scenarios: CH-CLASS-10

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

When `:exclude-members:` removes all properties or all methods, "Property Summary" or "Method Summary" stays with nothing under it. Members removed by the private or undoc filters leave no heading.

## Why it may be wrong

Users see headings over empty lists.

## Comments
