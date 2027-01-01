# apidoc sections titled by path get dupnames

Status: done
Scenarios: CH-APIDOC-08

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

On the Global page, sections titled `thing.m` and `thing.mlapp` equal the objects' names, so docutils marks them `dupnames` and drops the sections' implicit targets.

## Why it may be wrong

Harmless but untidy; the same likely holds for other path-titled sections.

## Comments

Triage 2026-12-12 (planning session; the maintainer may revise): defect. Minor: drops the sections' targets.

- 2026-12-30: set to `done`. PR 13 of big-update-try-2 (#396) lists it under "Ready issues it resolves" ([its ticket](../../big-update-try-2/issues/14-pr-13-command-and-apidoc-pages.md)), and the audit of 2026-12-21 ([the triage](../../1.0-open-issues/triage.md), "Sources") found a test or snapshot that pins the fix. The status line had not been changed.
