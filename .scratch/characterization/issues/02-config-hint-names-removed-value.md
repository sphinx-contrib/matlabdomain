# The close-match hint for an unknown name can name a removed value

Status: ready-for-agent
Scenarios: CH-CONFIG-01

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

`matlab_srcdir` in conf.py gives "(did you mean matlab_src_dir?)"; `matlab_src_dir` was removed and is itself an error.

## Why it may be wrong

Following the hint leads straight to the next error.

## Comments

Triage 2026-12-12 (planning session; the maintainer may revise): defect. B: the hint names the replacement, not a removed value.
