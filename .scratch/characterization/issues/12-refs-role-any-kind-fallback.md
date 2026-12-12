# A role that finds nothing of its own kind links an object of any kind

Status: ready-for-agent
Scenarios: CH-REFS-01, CH-FTYPE-01, CH-FTYPE-03, CH-FTYPE-04

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

`:mat:func:` links a class (text `geom.Circle()`) or an app (`Application()`), `:mat:class:` links an app, `:mat:app:`thing`` links the function `thing.m`. Roles narrow to their kind only when several objects match, so a wrong-kind role links silently, even under `-n`.

## Why it may be wrong

The role's kind is ignored, and the link text gets the wrong decoration.

## Comments

Triage 2026-12-12 (planning session; the maintainer may revise): defect. D: keep the lenient match (as Sphinx's Python domain) but decorate the text by the target's real kind.
