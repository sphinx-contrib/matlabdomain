# Encoding warnings spell UTF-8 two ways

Status: ready-for-agent
Scenarios: CH-FAULT-04

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

The BOM-plus-invalid-byte case says "not valid utf-8"; the fallback case says "UTF-8".

## Why it may be wrong

Minor wording.

## Comments

Triage 2026-12-12 (planning session; the maintainer may revise): defect. Minor wording.
