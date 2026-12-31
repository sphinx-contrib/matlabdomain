# One comment block between two properties documents both

Status: done
Scenarios: CH-HELP-05

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

A block between `Limit = 10` and `Floor = 0` is the help of both: the "next line" rule for the first and the "line above" rule for the second both match. Enumerations behave the same way.

## Why it may be wrong

It follows the written rules, but one comment meant for one member shows twice.

## Comments

Triage 2026-12-12 (planning session; the maintainer may revise): check in MATLAB. What `help Cls.Limit` and `help Cls.Floor` show for one block between them; check in R2025b.

Checked 2026-12-13 in MATLAB R2026b Update 1 (R2025b is not installed; the status is left for the maintainer): with one block between `Limit = 10` and `Floor = 0`, `help Cls.Floor` shows the block and `help Cls.Limit` shows none. A comment on the lines below a member is never that member's help, also before a blank line or `end`. A comment on the member's own line is its help; with a block above as well, the block above wins. A block above that a blank line separates from the member does not count. Events, enumeration members and abstract method signatures behave the same.

2026-12-13, the maintainer: follow MATLAB. One block between two members is the help text of the member below only; a comment on the lines below a member is never its help. Built by `filetypes.m.parser` in PR 1 (foundation commit 5); the snapshot of CH-HELP-05 changes. A comment on the line of a member over several lines is CHF-68.

Checked 2026-12-13 in MATLAB R2026b Update 3, while building `filetypes.m.parser` (foundation commit 5), with `help Cls.Member` on a `handle` class: a comment on the line of a block's keyword (`properties % on the header`), followed by `% above A` and then `A = 1`, gives `A` the help `above A` only; `properties % header only` followed directly by `B = 2` gives `B` no help; an `events % ...` line behaves the same. So the first line of the block above a member is left out whenever it stands on a line of code, not only on the last line of the member before. `big-update` made the keyword line's comment part of the first member's help. The parser spec's member rule says so, and the parser follows MATLAB.

- 2026-12-30: set to `done`. PR 1 of big-update-try-2 (#381) lists it under "Ready issues it resolves" ([its ticket](../../big-update-try-2/issues/02-pr-01-foundation.md)), and the audit of 2026-12-21 ([the triage](../../1.0-open-issues/triage.md), "Sources") found a test or snapshot that pins the fix. The status line had not been changed.
