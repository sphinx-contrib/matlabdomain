# A `%` line after a comment on the declaration line ends the search for help

Status: done
Scenarios: none

A difference from MATLAB, found while building `filetypes.m.parser` in PR 1 (foundation commit 5), in the style of CHF-67 and CHF-68. No scenario snapshots it.

## What happens

On `big-update`, when the block after a function's declaration starts with a comment on the declaration line and its other lines give no text, the parser goes on to the next comment block and takes it as help:

```matlab
function fnempty % on decl
%

% next block
x = 1;
end
```

`big-update` gives `fnempty` the help "next block". It gives the same help when the `%` line is left out.

## What MATLAB does

Checked 2026-12-13 in MATLAB R2026b Update 3, with `help fnempty`:

- With the `%` line, as above: no help text.
- Without it (`function fnempty2 % on decl`, a blank line, `% next block`): "next block".

So the comment block after the declaration is the block after as long as it has a line besides the one on the declaration line, even when that line gives no text; only when no line is left does the next block count.

## Recommendation

Follow MATLAB, as for CHF-67 and CHF-68. `filetypes.m.parser` already builds it: `parser.md` says "When no line is left, the comment block that follows it is the block after; when a line is left that gives no text, there is no help text." The change is small and only touches files that write an empty `%` line under a commented declaration.

## Comments

- 2026-12-13, the director of PR 1: built as MATLAB does in foundation commit 5, with a row in `tests/test_m_parser.py`; waits for the maintainer's decision. If the decision is to keep `big-update`'s behaviour, the rule in `parser.md` and the row change back.
- 2026-12-14: The maintainer confirmed: follow MATLAB. Built in foundation commit 5 (58d88f6) of PR 1; done when PR 1 merges.

- 2026-12-30: set to `done`. PR 1 of big-update-try-2 (#381) lists it under "Ready issues it resolves" ([its ticket](../../big-update-try-2/issues/02-pr-01-foundation.md)), and the audit of 2026-12-21 ([the triage](../../1.0-open-issues/triage.md), "Sources") found a test or snapshot that pins the fix. The status line had not been changed.
