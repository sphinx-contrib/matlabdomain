# Another project's mat.ambiguous for a namespace lists folders that are not that namespace

Status: ready-for-agent
Scenarios: CH-REFS-07

A known defect of `big-update`, recorded as G4-u before the characterization suite was built (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

For a namespace name from another project's inventory, the list of objects in the `mat.ambiguous` warning takes every folder reference whose trailing `+` parts form the name (`_plus_name`): with `x/+p/`, `y/+p/` and `z/@C/+p/` it lists all three. The library's own warning and list page have only the first two, because `mat_naming.folder_namespace` applies MATLAB's rules (a `+p` inside a class folder is not the namespace `p`).

## Why it may be wrong

Local and external resolution should follow the same MATLAB rules.

## Comments
