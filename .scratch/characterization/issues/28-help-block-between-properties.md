# One comment block between two properties documents both

Status: needs-triage
Scenarios: CH-HELP-05

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

A block between `Limit = 10` and `Floor = 0` is the help of both: the "next line" rule for the first and the "line above" rule for the second both match. Enumerations behave the same way.

## Why it may be wrong

It follows the written rules, but one comment meant for one member shows twice.

## Comments
