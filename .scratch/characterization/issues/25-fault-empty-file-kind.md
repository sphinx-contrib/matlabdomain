# mat.empty_code_file says "documented as a script" while autofunction documents a function

Status: ready-for-agent
Scenarios: CH-FAULT-03
Related: FT1-R8 (matlabdomain-ai-files/open-items.md)

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

A blank file documented with `mat:autofunction` is `mat:function` in the inventory, and both `:mat:func:` and `:mat:scpt:` link it.

## Why it may be wrong

The warning and the result disagree.

## Comments

Triage 2026-12-12 (planning session; the maintainer may revise): defect. E: the warning and the result agree.

2026-12-14, PR 1 (foundation commit 6, `filetypes.m.file_type`): what "no character other than white space" means, checked in MATLAB R2026b Update 3. A file of a space and a tab, of a form feed (U+000C) or of a vertical tab (U+000B) runs and passes `checkcode`. A file of U+00A0, U+2028, U+0085 or U+001C fails to run with "Invalid text character" and `checkcode` reports "Invalid text character(s)". So white space is MATLAB's: space, tab, form feed, vertical tab and the line ends; such a file is empty, a script, and gets `mat.empty_code_file`. A file of U+00A0 is code, a script, and gets the syntax-error `mat.invalid_matlab` from `parse` (tree-sitter reads it as an error too); Python's `str.strip()` would have made it empty and given it both warnings. The spec `file_type.md` now says so.
