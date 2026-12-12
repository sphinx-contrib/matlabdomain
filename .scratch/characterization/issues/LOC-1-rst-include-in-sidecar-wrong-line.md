# Warnings in and after .. include:: in an .rst sidecar doc are reported at the wrong place

Status: ready-for-agent
Scenarios: CH-SIDECAR-03

A known defect of `big-update`, recorded as LOC-1 before the characterization suite was built (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

In an `.rst` sidecar doc with `.. include::`, a warning from the included file and one from a line after the include are reported at later lines of the sidecar doc (`guide.rst:11` for `inc.rst:3`). Cause found: `_reporting_at` uses `lambda line: (path, line)`; a fix is `switch_source_input` in `parse_file`.

## Why it may be wrong

A warning must name the file and line it is about.

## Comments
