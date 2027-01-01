# Relative path references lose a leading dot

Status: done
Scenarios: CH-NAMES-07

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

`:mat:func:`../beta/f.m`` renders "/beta/f.m()" and its warning names "./beta/f.m". `./alpha/f.m` does not resolve, although `./` is the root's path reference.

## Why it may be wrong

Neither the text nor the warning is what was written.

## Comments

Triage 2026-12-12 (planning session; the maintainer may revise): defect. D: the spec states whether `./` and `../` are accepted; text and warning echo what was written.

- 2026-12-30: set to `done`. PR 4 of big-update-try-2 (#386) lists it under "Ready issues it resolves" ([its ticket](../../big-update-try-2/issues/05-pr-04-domain.md)), and the audit of 2026-12-21 ([the triage](../../1.0-open-issues/triage.md), "Sources") found a test or snapshot that pins the fix. The status line had not been changed.
