# mat:autoclass of a function with "See also" and auto-linking stops the build

Status: done
Scenarios: CH-REFS-10

A known defect of `big-update`, recorded as FT1-R9 before the characterization suite was built (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

`.. mat:autoclass:: f`, where `f.m` is a function whose help has `See also sin`, with `matlab_auto_link = "basic"`: the build stops with `AttributeError: 'MatFunction' object has no attribute 'methods'` (raised in `MatlabDocumenter.member_names`, reached from `_link_see_also_entry` and `_class_member_link`), exit 2 and Sphinx's crash report.

## Why it may be wrong

A wrong directive kind must not crash the build; it should warn and go on.

## Comments

- 2026-12-30: set to `done`. PR 6 of big-update-try-2 (#388) lists it under "Ready issues it resolves" ([its ticket](../../big-update-try-2/issues/07-pr-06-documenters.md)), and the audit of 2026-12-21 ([the triage](../../1.0-open-issues/triage.md), "Sources") found a test or snapshot that pins the fix. The status line had not been changed.
