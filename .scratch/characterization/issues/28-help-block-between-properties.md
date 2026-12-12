# One comment block between two properties documents both

Status: needs-info
Scenarios: CH-HELP-05

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

A block between `Limit = 10` and `Floor = 0` is the help of both: the "next line" rule for the first and the "line above" rule for the second both match. Enumerations behave the same way.

## Why it may be wrong

It follows the written rules, but one comment meant for one member shows twice.

## Comments

Triage 2026-12-12 (planning session; the maintainer may revise): check in MATLAB. What `help Cls.Limit` and `help Cls.Floor` show for one block between them; check in R2025b.
