# A block comment at the top of a script gives the whole block as help

Status: needs-triage
Scenarios: CH-CLASSIFY-01, CH-HELP-06

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

A script whose first comment is `%{ … %}` (with or without code after it) gets `{`, the block's lines and `}` as its help.

## Why it may be wrong

`docs/user-guide/help-text.rst` says a block comment gives just `{`, as it does for functions and classes. What MATLAB does for scripts is not checked.

## Comments
