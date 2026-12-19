# Relative path references lose a leading dot

Status: ready-for-agent
Scenarios: CH-NAMES-07

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

`:mat:func:`../beta/f.m`` renders "/beta/f.m()" and its warning names "./beta/f.m". `./alpha/f.m` does not resolve, although `./` is the root's path reference.

## Why it may be wrong

Neither the text nor the warning is what was written.

## Comments

Triage 2026-12-12 (planning session; the maintainer may revise): defect. D: the spec states whether `./` and `../` are accepted; text and warning echo what was written.
