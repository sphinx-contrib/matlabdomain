# A comment block after code is a script's help

Status: done
Scenarios: CH-HELP-06

A defect against MATLAB, found while checking CHF-23 in MATLAB; CH-HELP-06 snapshots it as `big-update` does it.

## What happens

A script's help text is its first comment block, also when code comes before it: `code_first.m` of the fixture `help-scripts` (`x = 1;`, then a comment, then `y = 2;`) gets that comment as help. A comment on a line of code starts the block too.

## What MATLAB does

Checked 2026-12-13 in MATLAB R2026b Update 1, with `help`:

- `x = 1;`, then `% comment`: no help (`code_first is a script.`).
- `x = 1; % comment` on the first line, a comment line below it: no help.
- Two blank lines, then `% comment`, then code: the comment is the help.
- `% comment` on the first line: the comment is the help.

So a script's help text is the first comment block only when no code stands before it; blank lines may.

## Comments

2026-12-13, the maintainer: follow MATLAB. Built by `filetypes.m.parser` in PR 1 (foundation commit 5): the help text of `code_first.m` in CH-HELP-06 becomes empty. The other cases of CH-HELP-06 and the 13 files of CH-CLASSIFY-01 have no code before their first comment, so nothing else there changes.

- 2026-12-30: set to `done`. PR 1 of big-update-try-2 (#381) lists it under "Ready issues it resolves" ([its ticket](../../big-update-try-2/issues/02-pr-01-foundation.md)), and the audit of 2026-12-21 ([the triage](../../1.0-open-issues/triage.md), "Sources") found a test or snapshot that pins the fix. The status line had not been changed.
