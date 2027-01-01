# A file type other than .m gets .m behaviour: naming, kind directives, unknown files

Status: done
Scenarios: CH-NAMES-08, CH-FTYPE-04, CH-APIDOC-08, CH-QSTART-04

A known defect of `big-update`, recorded as FT1-R8 before the characterization suite was built (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

Naming applies the `.m` rules to every file (`mat_types.name_sources` calls `form_matlab_name` for each), so `thing.m` next to `thing.mlapp` is one MATLAB name of two files: `.. mat:autofunction:: thing` warns `mat.ambiguous` (a role narrows to its kind, the directive does not), `scmd apidoc` says "thing is defined by several files", and `scmd quickstart` lists it under "Duplicate MATLAB names". A kind directive takes a file of any kind: `mat:autoclass` on a function file, `mat:autofunction` or `mat:autoclass` on an app, and `mat:autoapplication` on a function each document the file as the directive's kind, with no warning, and `objects.inv` records that kind. Also reported, not snapshotted here: a file its handler reads as `unknown`, named in `:members:` with `:undoc-members:`, is documented as a script; and from another project a kind role to a name with one object warns "matches several objects".

## Why it may be wrong

A file type is an add (ADR 0003, decision 18): its handler, not the core, decides its naming and kinds, and a directive of one kind should not document a file of another kind silently.

## Comments

- 2026-12-30: set to `done`. PR 6 of big-update-try-2 (#388) lists it under "Ready issues it resolves" ([its ticket](../../big-update-try-2/issues/07-pr-06-documenters.md)), and the audit of 2026-12-21 ([the triage](../../1.0-open-issues/triage.md), "Sources") found a test or snapshot that pins the fix. The status line had not been changed.
