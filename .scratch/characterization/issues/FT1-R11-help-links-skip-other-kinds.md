# "See also" entries and auto-links link only classes and functions

Status: ready-for-agent
Scenarios: CH-REFS-09

A known defect of `big-update`, recorded as FT1-R11 before the characterization suite was built (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

"See also" entries and `matlab_auto_link` link only names whose role is `class` or `func` (`mat_documenters._FILE_ROLES`). A script, an app or another kind in "See also" stays code text, with no warning, in both `"basic"` and `"all"`.

## Why it may be wrong

Every documented kind should be linkable from help text, including file types added later.

## Comments
