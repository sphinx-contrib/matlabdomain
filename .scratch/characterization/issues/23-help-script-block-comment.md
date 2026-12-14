# A block comment at the top of a script gives the whole block as help

Status: ready-for-agent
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
