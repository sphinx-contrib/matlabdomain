# A block comment at the top of a script gives the whole block as help

Status: done
Scenarios: CH-CLASSIFY-01, CH-HELP-06

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

A script whose first comment is `%{ … %}` (with or without code after it) gets `{`, the block's lines and `}` as its help.

## Why it may be wrong

`docs/user-guide/help-text.rst` says a block comment gives just `{`, as it does for functions and classes. What MATLAB does for scripts is not checked.

## Comments

Triage 2026-12-12 (planning session; the maintainer may revise): check in MATLAB. What `help` shows for a script starting with `%{ ... %}`; check in R2025b.

Checked 2026-12-13 in MATLAB R2026b Update 1 (R2025b is not installed; the status is left for the maintainer): `help` of a script that starts with `%{ ... %}`, with or without code after the block, shows `{` alone, as it does for a function. So the user guide is right and the pinned behaviour is not MATLAB's. Also seen: `help` shows nothing for a script whose first comment follows code; `big-update` takes that comment as the script's help, and no issue covers it.

2026-12-13, the maintainer: follow MATLAB. A script that starts with a `%{ ... %}` block gets `{` alone. Built by `filetypes.m.parser` in PR 1 (foundation commit 5); the snapshots of CH-HELP-06 and CH-CLASSIFY-01 change. The script whose first comment follows code is CHF-67.

2026-12-14, PR 1 (foundation commit 6, `filetypes.m.file_type`): nested block comments, checked in MATLAB R2026b Update 3. MATLAB nests them: in `%{` / `%{` / `%}` / `function f` / `%}` / `disp(...)` the `function` line is inside the outer block, and the file runs as a script; in `%{` / `%{` / `%}` / `x = 1` / `%}` / `function nested_fn` the file is a function. tree-sitter-matlab nests them the same way (the parser's `found` is `SCRIPT` and `FUNCTION`). The spec of `classify` said a block ran "to the next line that is exactly `%}`", which classified both files the other way and gave each, valid MATLAB, a false `mat.invalid_matlab` for the disagreement; `classify` now nests, and the spec says so. `help` of a script that starts with `%{` / `%{` / `Inner.` / `%}` / `Outer.` / `%}` shows `{` and `{`, which is what the parser gives (`'{\n{'`); nothing to change there.

- 2026-12-30: set to `done`. PR 1 of big-update-try-2 (#381) lists it under "Ready issues it resolves" ([its ticket](../../big-update-try-2/issues/02-pr-01-foundation.md)), and the audit of 2026-12-21 ([the triage](../../1.0-open-issues/triage.md), "Sources") found a test or snapshot that pins the fix. The status line had not been changed.
