# :mat:sidecar: renders its default title as inline and explicit text as literal

Status: needs-triage
Scenarios: CH-REFS-01, CH-SIDECAR-01

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

Without text the title is `<inline>`; with text it is `<literal>` (code font).

## Why it may be wrong

Minor inconsistency.

## Comments
