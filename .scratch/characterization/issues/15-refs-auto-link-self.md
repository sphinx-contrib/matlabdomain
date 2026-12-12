# matlab_auto_link = "all" links a function's name to itself in its own summary

Status: ready-for-agent
Scenarios: CH-REFS-09

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

"tool Run the tool." in `tool.m`'s help gets two links to `tool` itself.

## Why it may be wrong

A self-link adds nothing and looks odd.

## Comments

Triage 2026-12-12 (planning session; the maintainer may revise): defect. D: no self-links.
