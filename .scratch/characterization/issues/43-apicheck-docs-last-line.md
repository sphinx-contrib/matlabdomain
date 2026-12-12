# The api-check guide quotes Sphinx's last line wrongly for warnings only

Status: wontfix
Scenarios: CH-APICHECK-05

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

`docs/user-guide/api-check.rst` quotes "build finished with problems, 1 warning"; a run with only warning findings prints "build succeeded, 1 warning." (errors give "build finished with problems" and exit 1).

## Why it may be wrong

Docs and behaviour disagree.

## Comments

Triage 2026-12-12 (planning session; the maintainer may revise): intended. The behaviour is Sphinx's own wording; fix `docs/user-guide/api-check.rst`.
