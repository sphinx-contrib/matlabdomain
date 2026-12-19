# scmd skills list breaks words at hyphens

Status: ready-for-agent
Scenarios: CH-SKILLS-01

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

The wrapped descriptions split "sphinxcontrib-" / "matlabdomain" and "matlab-api-" / "check".

## Why it may be wrong

Names broken across lines cannot be copied.

## Comments

Triage 2026-12-12 (planning session; the maintainer may revise): defect. G
