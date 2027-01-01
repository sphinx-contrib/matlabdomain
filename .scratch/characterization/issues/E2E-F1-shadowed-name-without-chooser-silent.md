# With chooser pages on, a name of several objects without a chooser page stays text silently

Status: done
Scenarios: CH-ANCHORS-06

A known defect of `big-update`, recorded as E2E-F1 before the characterization suite was built (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

With `matlab_link_shadowed_files_to_chooser_pages`, `mat_urls.chooser_link` returns the text for a name of several objects that has no chooser page, and the `mat.ambiguous` warning given otherwise is skipped. Reproduced in a narrower form than first reported: a public `c/g.m` with a private `c/private/g.m` (a role in `c/`, "See also g" and `g` in the help stay text, no warning even with `-n`). Two private files with one name in different folders never both match, since a folder sees only its own `private/`.

## Why it may be wrong

A name that cannot be linked should warn, as it does with the option off.

## Comments

- 2026-12-30: set to `done`. PR 4 of big-update-try-2 (#386) lists it under "Ready issues it resolves" ([its ticket](../../big-update-try-2/issues/05-pr-04-domain.md)), and the audit of 2026-12-21 ([the triage](../../1.0-open-issues/triage.md), "Sources") found a test or snapshot that pins the fix. The status line had not been changed.
