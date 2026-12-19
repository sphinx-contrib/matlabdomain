# The signature of an uncallable file at the root splits at the dot of .m

Status: ready-for-agent
Scenarios: CH-NAMES-08, CH-NAMES-10

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

`bad-name.m` gets the prename `bad-name.` and the name `m`; a 64-character root file under R2024a gets `name_of_64_…x.` and `m`. Uncallable files in folders split at the last `/` (`+for/` and `nm_kw.m`).

## Why it may be wrong

The signature shows a name that is neither the MATLAB name nor the path reference.

## Comments

Triage 2026-12-12 (planning session; the maintainer may revise): defect. A signature shows the MATLAB name or the path reference, never a mix.
