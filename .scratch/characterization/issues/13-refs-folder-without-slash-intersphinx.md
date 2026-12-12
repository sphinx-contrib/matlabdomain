# :mat:folder: without a trailing slash resolves locally but not through intersphinx

Status: ready-for-agent
Scenarios: CH-REFS-01, CH-REFS-06

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

`:mat:folder:`util`` links in the library itself; from another project it is `ref.folder` not found.

## Why it may be wrong

`docs/user-guide/linking-projects.rst` does not list this among the differences.

## Comments

Triage 2026-12-12 (planning session; the maintainer may revise): defect. D
