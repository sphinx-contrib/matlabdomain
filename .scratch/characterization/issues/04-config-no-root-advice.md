# Without a project root, mat.not_found does not mention matlab_src_code_project_root

Status: done
Scenarios: CH-CONFIG-08

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

With `matlab_src_code_project_root` unset, `mat:autofunction` and `mat:autofolder` warn `mat.not_found` and advise "a path reference, a MATLAB name, or a mat:currentfolder directive". Nothing says the project root is unset. Manual objects get `module="./"`.

## Why it may be wrong

The advice never names the real cause.

## Comments

Triage 2026-12-12 (planning session; the maintainer may revise): defect. B: say that the project root is unset.

- 2026-12-30: set to `done`. PR 6 of big-update-try-2 (#388) lists it under "Ready issues it resolves" ([its ticket](../../big-update-try-2/issues/07-pr-06-documenters.md)), and the audit of 2026-12-21 ([the triage](../../1.0-open-issues/triage.md), "Sources") found a test or snapshot that pins the fix. The status line had not been changed.
