# scmd skills install with -d pointing at a file gives a raw traceback

Status: done
Scenarios: CH-SKILLS-06

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

The command ends with a Python traceback and `NotADirectoryError: [Errno 20] Not a directory: 'skills/setting-up-a-project'`, exit 1 (the same code as "folder exists").

## Why it may be wrong

Other errors are one `scmd skills install: error:` line; the docs list no such case. An unwritable folder is probably the same (not checked).

## Comments

Triage 2026-12-12 (planning session; the maintainer may revise): defect. G

- 2026-12-30: set to `done`. PR 20 of big-update-try-2 (#403) lists it under "Ready issues it resolves" ([its ticket](../../big-update-try-2/issues/21-pr-20-skills-command.md)), and the audit of 2026-12-21 ([the triage](../../1.0-open-issues/triage.md), "Sources") found a test or snapshot that pins the fix. The status line had not been changed.
