# Turning matlab_stable_urls off leaves the old stable-address files in the output

Status: done
Scenarios: CH-INCR-04

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

After an incremental build with `-D matlab_stable_urls=0`, every `mat/ref/*` and `mat/name/*` page, `mat/refs.js` and `404.html` from the first build stay; `mat/choosers.json` is removed. A clean build has none of them.

## Why it may be wrong

A site deployed from that output serves stale redirect pages.

## Comments

Triage 2026-12-12 (planning session; the maintainer may revise): defect. F: the build owns these files (ownership markers) and removes them.

- 2026-12-30: set to `done`. PR 7 of big-update-try-2 (#389) lists it under "Ready issues it resolves" ([its ticket](../../big-update-try-2/issues/08-pr-07-html-output.md)), and the audit of 2026-12-21 ([the triage](../../1.0-open-issues/triage.md), "Sources") found a test or snapshot that pins the fix. The status line had not been changed.
