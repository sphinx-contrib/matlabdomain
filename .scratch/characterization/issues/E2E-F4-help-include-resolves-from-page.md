# An included file in help text resolves images and nested includes from the page

Status: ready-for-agent
Scenarios: CH-HELP-10

A known defect of `big-update`, recorded as E2E-F4 before the characterization suite was built (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

When help text includes a file (`.. include::`), images and nested includes inside that file resolve from the page that renders the help, not from the included file's folder as they do in sidecar docs. Aligning them moves image targets, so it changes links.

## Why it may be wrong

Paths in a file should mean the same wherever the file is rendered.

## Comments
