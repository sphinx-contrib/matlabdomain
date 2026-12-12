# An unknown matlab_* name given with -D is only Sphinx's warning

Status: needs-triage
Scenarios: CH-CONFIG-01

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

`-D matlab_srcdir=code` gives Sphinx's "unknown config value ... in override, ignoring" warning and the build succeeds (exit 0); the same name in conf.py is an error.

## Why it may be wrong

Decision 22 says an unknown `matlab_*` name is an error everywhere; the docs only say "every name in conf.py", so this may be intended.

## Comments
