# mat:folder of an ambiguous namespace name documents a folder that does not exist

Status: ready-for-agent
Scenarios: CH-NSPACE-04

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

`mat:folder:: multi` for a namespace in `x/+multi/` and `y/+multi/` warns `mat.ambiguous`, then documents `multi/` with an anchor `mat-multi/`, an index entry and an inventory entry `mat:folder multi/`.

## Why it may be wrong

After an ambiguity warning there should be no object, or the namespace.

## Comments

Triage 2026-12-12 (planning session; the maintainer may revise): defect. C
