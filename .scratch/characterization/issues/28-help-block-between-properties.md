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

Checked 2026-12-13 in MATLAB R2026b Update 1 (R2025b is not installed; the status is left for the maintainer): with one block between `Limit = 10` and `Floor = 0`, `help Cls.Floor` shows the block and `help Cls.Limit` shows none. A comment on the lines below a member is never that member's help, also before a blank line or `end`. A comment on the member's own line is its help; with a block above as well, the block above wins. A block above that a blank line separates from the member does not count. Events, enumeration members and abstract method signatures behave the same.
