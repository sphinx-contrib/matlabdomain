# A folder page lists one of several files with the same name, without a warning

Status: ready-for-agent
Scenarios: CH-FTYPE-03

A known defect of `big-update`, recorded as FT1-R10 before the characterization suite was built (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

`MatFolderDocumenter.get_object_members` and `MatModule.getter` keep one file per name: with `thing.m` and `thing.mlapp` in a folder, `:members:` lists only `thing.m` and nothing warns. Which file is kept follows the sorted file names, not the registration order that the architecture page names as the lookup order, so a new file type can hide a function.

## Why it may be wrong

Every file of a folder should be documented, or the loss reported.

## Comments
