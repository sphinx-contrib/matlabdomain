# A comment on the last line of a member over several lines is its help

Status: ready-for-agent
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
