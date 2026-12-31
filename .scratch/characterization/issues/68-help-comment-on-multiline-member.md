# A comment on the last line of a member over several lines is its help

Status: done
Scenarios: CH-CLASS-02

A defect against MATLAB, found while checking CHF-28 in MATLAB; CH-CLASS-02 snapshots it as `big-update` does it.

## What happens

A comment on the last line of a member written over several lines is that member's help: in the fixture `class-features`, `Props.m` gives `Table` (a default over three lines with `...`) and `Rows` (a matrix over three lines, no `...`) the comments on their last lines as help.

## What MATLAB does

Checked 2026-12-13 in MATLAB R2026b Update 1, with `help Cls.Member` on a `handle` class:

- A comment on the line of a member on one line is its help (`Short = 1 % ...`).
- A comment on the last line of a member over several lines is no help, with `...` (`Long = [1, ...` / `2] % ...`) and without (`Rows = [1 2` / `3 4] % ...`, and a cell array over two lines).
- Such a comment is no one's help: when comment lines follow it and a member follows them, that member's help is the lines below only, as when the member above is on one line.
- A block above a member over several lines is its help, as for any member.

So a comment on a member's own line counts only when the member is on one line.

## Comments

2026-12-13, the maintainer: follow MATLAB. Built by `filetypes.m.parser` in PR 1 (foundation commit 5): `Table` and `Rows` of CH-CLASS-02 lose their help text. The member rule is the same for events, enumeration members, abstract method signatures and lines of an `arguments` block; MATLAB's `help` shows none of the last, so they follow the rule without a check of their own.

2026-12-14, the review of PR 1 (foundation commit 5): the conclusion above, "counts only when the member is on one line", is refined: the first line counts. Checked in MATLAB R2026b Update 3 with `help` on scratch classes: `Rows = [1 2 % First.` / `3 4]` gives `Rows` the help "First."; `Cols = [1 2 ... Cont.` / `3 4]` gives none, since the text after `...` is no comment; `Last = [1 2` / `3 4] % Last.` still gives none. A comment on a line where two members start is the first one's only: `A = 1; B = 2 % Shared.` in `properties` gives `A` "Shared." and `B` none (`help RvH.B` shows only "is a property"), and `E1, E2 % Both.` in `events` gives `E1` "Both." and `E2` none. `parser.md` and `filetypes.m.parser` follow both, with rows in `MEMBER_HELP`.

- 2026-12-30: set to `done`. PR 1 of big-update-try-2 (#381) lists it under "Ready issues it resolves" ([its ticket](../../big-update-try-2/issues/02-pr-01-foundation.md)), and the audit of 2026-12-21 ([the triage](../../1.0-open-issues/triage.md), "Sources") found a test or snapshot that pins the fix. The status line had not been changed.
