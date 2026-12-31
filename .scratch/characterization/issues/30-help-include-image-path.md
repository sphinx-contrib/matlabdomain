# An image in an included help file is written into the page with a source-relative path

Status: done
Scenarios: CH-HELP-10
Related: E2E-F4 (matlabdomain-ai-files/open-items.md)

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

The image path is made relative to the source folder (`api/img/pic.png`) and then written into the `src` of the page in `api/`, so the HTML would point to `api/api/img/pic.png`.

## Why it may be wrong

Wrong even if the file existed where E2E-F4 looks for it.

## Comments

Triage 2026-12-12 (planning session; the maintainer may revise): defect. With E2E-F4.

- 2026-12-30: set to `done`. PR 5 of big-update-try-2 (#387) lists it under "Ready issues it resolves" ([its ticket](../../big-update-try-2/issues/06-pr-05-help-text-and-embedded.md)), and the audit of 2026-12-21 ([the triage](../../1.0-open-issues/triage.md), "Sources") found a test or snapshot that pins the fix. The status line had not been changed.
