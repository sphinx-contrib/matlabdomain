# mat.ambiguous advises :mat:namespace: when that role was written

Status: ready-for-agent
Scenarios: CH-REFS-04

A known defect of `big-update`, recorded as E2E-F7 before the characterization suite was built (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

For a local `:mat:namespace:` role to a namespace of several folders that is not documented as a namespace, the warning still advises "... or mat:namespace, mat:autonamespace or :mat:namespace: for the whole namespace".

## Why it may be wrong

The advice names the role the user already wrote.

## Comments
