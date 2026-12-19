# apidoc sections titled by path get dupnames

Status: ready-for-agent
Scenarios: CH-APIDOC-08

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

On the Global page, sections titled `thing.m` and `thing.mlapp` equal the objects' names, so docutils marks them `dupnames` and drops the sections' implicit targets.

## Why it may be wrong

Harmless but untidy; the same likely holds for other path-titled sections.

## Comments

Triage 2026-12-12 (planning session; the maintainer may revise): defect. Minor: drops the sections' targets.
