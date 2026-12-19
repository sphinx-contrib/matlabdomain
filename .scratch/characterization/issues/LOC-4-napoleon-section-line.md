# A warning inside a napoleon Args:/Returns: section names the section's first line

Status: ready-for-agent
Scenarios: CH-HELP-09

A known defect of `big-update`, recorded as LOC-4 before the characterization suite was built (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

With `sphinx.ext.napoleon`, a problem on a line of a rewritten `Args:` or `Returns:` block of help text is reported at the block's first line (`napo.m:4` for line 6). A fix: align by text inside size-changing blocks in `follow_lines`. See also CHF-29 for a case with no line at all.

## Why it may be wrong

A warning must name the line it is about.

## Comments
