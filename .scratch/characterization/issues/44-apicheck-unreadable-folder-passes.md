# An unreadable folder drops out of the api-check summary and the check passes

Status: needs-triage
Scenarios: CH-APICHECK-06

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

The files of a folder with mode 000 are not counted anywhere; the build exits 0 with only a `mat.parse_error` warning. An unreadable file is counted as "1 unreadable".

## Why it may be wrong

A CI run could miss a whole folder.

## Comments
