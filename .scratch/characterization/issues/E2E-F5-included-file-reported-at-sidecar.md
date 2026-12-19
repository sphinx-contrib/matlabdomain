# A broken link or missing image in an included file is reported with the sidecar's path

Status: ready-for-agent
Scenarios: CH-SIDECAR-08

A known defect of `big-update`, recorded as E2E-F5 before the characterization suite was built (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

`matlab-api-check`'s `sidecar-links` rule reports a missing link target or image inside a file that a sidecar doc includes with the sidecar's path and the included file's line (`guide.rst:5` for line 5 of `parts/part.txt`). Help text runs no such check, so it does not show there.

## Why it may be wrong

The path and the line must belong to the same file.

## Comments
