# quickstart lists an unreadable file that apidoc left out as a duplicate name

Status: done
Scenarios: CH-QSTART-06
Related: FT1-R8 (matlabdomain-ai-files/open-items.md)

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

An unreadable `thing.m` is "left out" by apidoc, yet the report still lists it with `thing.mlapp` under "Duplicate MATLAB names"; apidoc gives no duplicate warning in that run.

## Why it may be wrong

The report and apidoc disagree.

## Comments

Triage 2026-12-12 (planning session; the maintainer may revise): defect. E, FT1-R8.

- 2026-12-30: set to `done`. PR 17 of big-update-try-2 (#400) lists it under "Ready issues it resolves" ([its ticket](../../big-update-try-2/issues/18-pr-17-quickstart-detect.md)), and the audit of 2026-12-21 ([the triage](../../1.0-open-issues/triage.md), "Sources") found a test or snapshot that pins the fix. The status line had not been changed.
