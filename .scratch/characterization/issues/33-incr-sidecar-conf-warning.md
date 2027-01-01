# "is not a sidecar doc (see matlab_src_sidecar_suffixes)" when a conf.py is the cause

Status: done
Scenarios: CH-INCR-05
Related: E2E-F6 (matlabdomain-ai-files/open-items.md)

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

After a `conf.py` is added to the folder of a sidecar doc, a clean build warns `old/notes.rst is not a sidecar doc (see matlab_src_sidecar_suffixes)`; the suffix is configured.

## Why it may be wrong

The message names the wrong cause.

## Comments

Triage 2026-12-12 (planning session; the maintainer may revise): defect. B, E2E-F6.

- 2026-12-30: set to `done`. PR 10 of big-update-try-2 (#393) lists it under "Ready issues it resolves" ([its ticket](../../big-update-try-2/issues/11-pr-10-sidecars.md)), and the audit of 2026-12-21 ([the triage](../../1.0-open-issues/triage.md), "Sources") found a test or snapshot that pins the fix. The status line had not been changed.
