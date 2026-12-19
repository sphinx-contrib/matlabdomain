# Files in an @ folder without a classdef get dotted function names

Status: needs-triage
Scenarios: CH-NAMES-08, CH-FAULT-01
Related: FT1-R8 (matlabdomain-ai-files/open-items.md)

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

`@OldStyle/display.m` is the function `OldStyle.display`, `@Bad/bad_fn.m` is `Bad.bad_fn`, `@ClassFolderWithoutClassDefinition/no_class.m` is `ClassFolderWithoutClassDefinition.no_class`. `:mat:func:`display`` and `:mat:class:`Bad`` do not resolve.

## Why it may be wrong

No MATLAB call uses these names. Possibly intended for old-style classes.

## Comments

Triage 2026-12-12 (planning session; the maintainer may revise): ask the maintainer. Are old-style classes (`@` folder without `classdef`) in scope? Recommendation: document the `@` folder as a class with those methods, as MATLAB treats it. Related: FT1-R8.
