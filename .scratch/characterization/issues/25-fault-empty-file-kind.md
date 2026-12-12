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
