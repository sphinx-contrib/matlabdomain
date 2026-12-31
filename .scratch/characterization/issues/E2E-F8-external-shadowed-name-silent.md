# An :external: role to a shadowed name without a chooser entry is silent text

Status: done
Scenarios: CH-REFS-08

A known defect of `big-update`, recorded as E2E-F8 before the characterization suite was built (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

With `matlab_link_shadowed_files_to_chooser_pages`, an `:external:` role to a name of several objects in an inventory that has no chooser entry (a library built with `matlab_stable_urls = False`) is plain text with no warning, even under `-n`; the plain role already was. Sphinx used to report it as not found.

## Why it may be wrong

A link that cannot be made should warn.

## Comments

- 2026-12-30: set to `done`. PR 12 of big-update-try-2 (#395) lists it under "Ready issues it resolves" ([its ticket](../../big-update-try-2/issues/13-pr-12-external.md)), and the audit of 2026-12-21 ([the triage](../../1.0-open-issues/triage.md), "Sources") found a test or snapshot that pins the fix. The status line had not been changed.
