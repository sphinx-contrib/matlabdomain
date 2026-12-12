# Without a project root, mat.not_found does not mention matlab_src_code_project_root

Status: ready-for-agent
Scenarios: CH-CONFIG-08

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

With `matlab_src_code_project_root` unset, `mat:autofunction` and `mat:autofolder` warn `mat.not_found` and advise "a path reference, a MATLAB name, or a mat:currentfolder directive". Nothing says the project root is unset. Manual objects get `module="./"`.

## Why it may be wrong

The advice never names the real cause.

## Comments

Triage 2026-12-12 (planning session; the maintainer may revise): defect. B: say that the project root is unset.
