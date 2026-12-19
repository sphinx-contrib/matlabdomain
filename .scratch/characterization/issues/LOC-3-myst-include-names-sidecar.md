# A MyST warning in an {include}d Markdown file names the sidecar doc

Status: ready-for-agent
Scenarios: CH-SIDECAR-05

A known defect of `big-update`, recorded as LOC-3 before the characterization suite was built (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

A MyST warning from a `.md` file included with `{include}` in a sidecar doc names the sidecar doc, not the included file (`mdinc.md:4` for `part.md:3`). A fix: use `document["source"]` in `SidecarRenderer.create_warning`. On myst-parser before 5.2 the line is also one too high (MyST #1165, fixed in 5.2.0; the locked 5.1.0 shows it); MyST PR #1175 fixes the file name upstream.

## Why it may be wrong

A warning must name the file and line it is about.

## Comments
