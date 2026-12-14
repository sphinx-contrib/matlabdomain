# The :members: warning of a folder mentions `__all__`

Status: ready-for-agent
Scenarios: CH-NSPACE-05

A known defect of `big-update`, recorded as E2E-F3 before the characterization suite was built (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

A name in a folder's `:members:` that is not a member gives "missing attribute mentioned in :members: or `__all__`: folder tools, attribute X". The namespace version says "in :members:" only.

## Why it may be wrong

MATLAB folders have no `__all__`; the wording is Python autodoc's.

## Comments
